import sys
import tempfile
import time
import uuid
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from admin_api import period_bounds
from app import create_app
from database import connection
from service import token_hash


class TestAndroidAdminApi(unittest.TestCase):
    admin_email = 'android-operator@example.test'
    admin_password = 'AndroidOperator123'
    customer_email = 'android-customer@example.test'
    customer_password = 'AndroidCustomer123'
    prefix = '/api/admin/v1'

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.database = Path(self.work.name) / 'android-admin.db'
        self.app = create_app({'DATABASE': self.database, 'TESTING': True,
                               'SECRET_KEY': 'android-admin-test-' * 3})
        self.client = self.app.test_client()

    def create_admin(self):
        result = self.app.test_cli_runner().invoke(
            args=['admin', 'create-user', '--name', 'Android Operator', '--email', self.admin_email],
            input=f'{self.admin_password}\n{self.admin_password}\n')
        self.assertEqual(result.exit_code, 0, result.output)

    def create_customer_and_order(self):
        created = self.client.post('/api/auth/register', json={
            'name': 'Android Customer', 'email': self.customer_email,
            'password': self.customer_password,
        })
        self.assertEqual(created.status_code, 201)
        response = self.client.post('/api/auth/login', json={
            'email': self.customer_email, 'password': self.customer_password,
        })
        customer_token = response.json['token']
        customer_auth = {'Authorization': 'Bearer ' + customer_token}
        address = {'recipient': 'Android Customer', 'phone': '0901234567',
                   'province': 'Ha Noi', 'district': 'Ba Dinh', 'ward': 'Phuc Xa',
                   'detail': '1 Test Street'}
        self.assertEqual(self.client.put('/api/address', headers=customer_auth,
                                         json=address).status_code, 200)
        order = self.client.post('/api/orders', headers={
            **customer_auth, 'Idempotency-Key': uuid.uuid4().hex,
        }, json={'items': [{'product_id': 1, 'quantity': 2},
                           {'product_id': 2, 'quantity': 1}]})
        self.assertEqual(order.status_code, 201, order.json)
        return customer_token, order.json['id'], order.json['total_price_vnd']

    def admin_login(self):
        response = self.client.post(self.prefix + '/auth/login', json={
            'email': self.admin_email, 'password': self.admin_password,
        })
        self.assertEqual(response.status_code, 200, response.json)
        return response.json['token']

    def test_login_permissions_detail_updates_dashboard_and_revocation(self):
        self.create_admin()
        customer_token, order_id, order_total = self.create_customer_and_order()

        self.assertEqual(self.client.get(self.prefix + '/dashboard').status_code, 401)
        self.assertEqual(self.client.post(self.prefix + '/auth/login', json={
            'email': self.customer_email, 'password': self.customer_password,
        }).status_code, 401)
        self.assertEqual(self.client.post(self.prefix + '/auth/login', json={
            'email': self.admin_email, 'password': 'IncorrectPassword123',
        }).status_code, 401)

        admin_token = self.admin_login()
        headers = {'Authorization': 'Bearer ' + admin_token}
        self.assertTrue(self.client.get(self.prefix + '/auth/session', headers=headers).json['user']['id'])
        self.assertEqual(self.client.get(self.prefix + '/dashboard',
                                         headers={'Authorization': 'Bearer ' + customer_token}).status_code, 401)
        self.assertEqual(self.client.get(self.prefix + '/orders', headers={
            'Authorization': 'Bearer ordinary-web-token',
        }).status_code, 401)

        dashboard = self.client.get(self.prefix + '/dashboard?period=today', headers=headers)
        self.assertEqual(dashboard.status_code, 200, dashboard.json)
        self.assertEqual(dashboard.json['counts']['orders'], 1)
        self.assertEqual(dashboard.json['counts']['pending'], 1)
        self.assertEqual(dashboard.json['needs_confirmation'], 1)
        self.assertEqual(dashboard.json['completed_value_vnd'], 0)
        self.assertEqual(dashboard.json['latest_orders'][0]['total_price_vnd'], order_total)

        listing = self.client.get(self.prefix + f'/orders?q=%23{order_id}&status=pending&page=1',
                                  headers=headers)
        self.assertEqual(listing.status_code, 200, listing.json)
        self.assertEqual(listing.json['total'], 1)
        self.assertEqual(listing.json['items'][0]['id'], order_id)
        self.assertNotIn('1 Test Street', str(listing.json))
        self.assertEqual(self.client.get(self.prefix + '/orders?status=unknown',
                                         headers=headers).status_code, 400)
        self.assertEqual(self.client.get(self.prefix + '/orders?q=not-an-order',
                                         headers=headers).status_code, 400)
        self.assertEqual(self.client.get(self.prefix + '/orders?page=999',
                                         headers=headers).json['page'], 1)
        period_listing = self.client.get(
            self.prefix + '/orders?from_utc=' + dashboard.json['period_start_utc'].replace(' ', '%20') +
            '&to_utc=' + dashboard.json['period_end_utc'].replace(' ', '%20'),
            headers=headers)
        self.assertEqual(period_listing.status_code, 200, period_listing.json)
        self.assertEqual(period_listing.json['total'], 1)
        with connection(self.database) as db:
            db.execute('UPDATE orders SET created_at=? WHERE id=?',
                       (dashboard.json['period_start_utc'], order_id))
        customer_auth = {'Authorization': 'Bearer ' + customer_token,
                         'Idempotency-Key': uuid.uuid4().hex}
        second_order = self.client.post('/api/orders', headers=customer_auth, json={
            'items': [{'product_id': 1, 'quantity': 1}],
        })
        self.assertEqual(second_order.status_code, 201, second_order.json)
        with connection(self.database) as db:
            db.execute('UPDATE orders SET created_at=? WHERE id=?',
                       (dashboard.json['period_end_utc'], second_order.json['id']))
        boundary_dashboard = self.client.get(self.prefix + '/dashboard?period=today', headers=headers)
        self.assertEqual(boundary_dashboard.status_code, 200)
        self.assertEqual(boundary_dashboard.json['counts']['orders'], 1)

        detail_path = self.prefix + f'/orders/{order_id}'
        detail = self.client.get(detail_path, headers=headers)
        self.assertEqual(detail.status_code, 200, detail.json)
        self.assertEqual(len(detail.json['items']), 2)
        self.assertEqual(detail.json['address_snapshot']['detail'], '1 Test Street')
        self.assertEqual(detail.json['allowed_transitions'], ['confirmed', 'cancelled'])

        for previous, target in (('pending', 'confirmed'), ('confirmed', 'shipping'),
                                 ('shipping', 'completed')):
            changed = self.client.put(detail_path + '/status', headers=headers,
                                      json={'expected_status': previous, 'status': target})
            self.assertEqual(changed.status_code, 200, changed.json)
            self.assertEqual(changed.json['status'], target)

        self.assertEqual(self.client.put(detail_path + '/status', headers=headers, json={
            'expected_status': 'shipping', 'status': 'completed',
        }).status_code, 409)
        self.assertEqual(self.client.put(detail_path + '/status', headers=headers, json={
            'expected_status': 'completed', 'status': 'cancelled',
        }).status_code, 409)

        current_detail = self.client.get(detail_path, headers=headers).json
        self.assertEqual([entry['status'] for entry in current_detail['status_history']],
                         ['pending', 'confirmed', 'shipping', 'completed'])
        self.assertTrue(all(entry['actor'] == 'Android Operator'
                            for entry in current_detail['status_history'][1:]))
        customer_order = self.client.get(f'/api/orders/{order_id}', headers={
            'Authorization': 'Bearer ' + customer_token,
        })
        self.assertEqual(customer_order.status_code, 200)
        self.assertEqual(customer_order.json['status'], 'completed')
        refreshed_dashboard = self.client.get(self.prefix + '/dashboard?period=today', headers=headers)
        self.assertEqual(refreshed_dashboard.json['completed_value_vnd'], order_total)
        self.assertEqual(refreshed_dashboard.json['counts']['completed'], 1)

        self.assertEqual(self.client.post(self.prefix + '/auth/logout', headers=headers,
                                          json={}).status_code, 200)
        self.assertEqual(self.client.get(self.prefix + '/auth/session', headers=headers).status_code, 401)

    def test_web_sessions_do_not_authenticate_android_and_expired_sessions_are_rejected(self):
        self.create_admin()
        with connection(self.database) as db:
            operator_id = db.execute('SELECT id FROM users WHERE email=?',
                                     (self.admin_email,)).fetchone()['id']
            web_token = 'web-session-for-android-rejection'
            db.execute('INSERT INTO admin_sessions(token_hash,user_id,expires_at,session_kind) '
                       'VALUES(?,?,? ,\'web\')',
                       (token_hash(web_token), operator_id, int(time.time()) + 300))
        self.assertEqual(self.client.get(self.prefix + '/auth/session', headers={
            'Authorization': 'Bearer ' + web_token,
        }).status_code, 401)

        admin_token = self.admin_login()
        with connection(self.database) as db:
            db.execute('UPDATE admin_sessions SET expires_at=? WHERE token_hash=?',
                       (int(time.time()) - 1, token_hash(admin_token)))
        self.assertEqual(self.client.get(self.prefix + '/auth/session', headers={
            'Authorization': 'Bearer ' + admin_token,
        }).status_code, 401)

    def test_legacy_web_admin_sessions_migrate_and_stay_web_only(self):
        self.create_admin()
        with connection(self.database) as db:
            db.execute('DROP INDEX idx_admin_sessions_user')
            db.execute('ALTER TABLE admin_sessions RENAME TO admin_sessions_old')
            db.execute('CREATE TABLE admin_sessions('
                       'token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, '
                       'expires_at INTEGER NOT NULL)')
            db.execute('INSERT INTO admin_sessions SELECT token_hash,user_id,expires_at FROM admin_sessions_old')
            db.execute('DROP TABLE admin_sessions_old')
            operator_id = db.execute('SELECT id FROM users WHERE email=?',
                                     (self.admin_email,)).fetchone()['id']
            legacy_token = 'legacy-web-token-from-before-the-migration'
            db.execute('INSERT INTO admin_sessions(token_hash,user_id,expires_at) VALUES(?,?,?)',
                       (token_hash(legacy_token), operator_id, int(time.time()) + 300))
        from database import init_db
        init_db(self.database)
        with connection(self.database) as db:
            migrated = db.execute('SELECT session_kind FROM admin_sessions WHERE token_hash=?',
                                  (token_hash(legacy_token),)).fetchone()
        self.assertEqual(migrated['session_kind'], 'web')
        response = self.client.get(self.prefix + '/auth/session', headers={
            'Authorization': 'Bearer ' + legacy_token,
        })
        self.assertEqual(response.status_code, 401)

    def test_dashboard_period_uses_vietnam_calendar_days_and_exclusive_end(self):
        now = datetime(2026, 12, 25, 19, 0, 0, tzinfo=timezone.utc)
        today_start, today_end = period_bounds('today', now)
        week_start, week_end = period_bounds('last_7_days', now)
        month_start, month_end = period_bounds('last_30_days', now)
        self.assertEqual(today_start, '2026-12-25 17:00:00')
        self.assertEqual(today_end, '2026-12-26 17:00:00')
        self.assertEqual(week_start, '2026-12-19 17:00:00')
        self.assertEqual(week_end, today_end)
        self.assertEqual(month_start, '2026-11-26 17:00:00')
        self.assertEqual(month_end, today_end)

        self.create_admin()
        headers = {'Authorization': 'Bearer ' + self.admin_login()}
        response = self.client.get(self.prefix + '/dashboard?period=invalid', headers=headers)
        self.assertEqual(response.status_code, 400)
        response = self.client.get(self.prefix + '/dashboard?period=last_7_days', headers=headers)
        self.assertEqual(response.status_code, 200)
        live_week_start, live_week_end = period_bounds('last_7_days')
        self.assertEqual(response.json['period_start_utc'], live_week_start)
        self.assertEqual(response.json['period_end_utc'], live_week_end)


if __name__ == '__main__':
    unittest.main()
