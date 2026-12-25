import re
import sys
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from database import connection, init_db


class TestAdmin(unittest.TestCase):
    email = 'operator@example.test'
    admin_password = 'OperatorTest123'
    customer_password = 'CustomerTest123'

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.db = Path(work.name) / 'admin.db'
        self.app = create_app({'DATABASE': self.db, 'TESTING': True, 'SECRET_KEY': 'test-key-' * 4})
        self.web = self.app.test_client()
        self.mobile = self.app.test_client()

    def create_admin(self):
        return self.app.test_cli_runner().invoke(
            args=['admin', 'create-user', '--name', 'Test Operator', '--email', self.email],
            input=f'{self.admin_password}\n{self.admin_password}\n',
        )

    def csrf(self, response):
        match = re.search(r'name="csrf_token" value="([^"]+)"', response.get_data(as_text=True))
        self.assertIsNotNone(match)
        return match[1]

    def web_login(self, email, password):
        return self.web.post('/admin/login', data={
            'email': email, 'password': password, 'csrf_token': self.csrf(self.web.get('/admin/login')),
        })

    def checkout(self):
        email = 'customer@example.test'
        response = self.mobile.post('/api/auth/register', json={
            'name': 'Test Customer', 'email': email, 'password': self.customer_password, 'role': 'admin',
        })
        self.assertEqual(response.status_code, 201)
        auth = self.mobile.post('/api/auth/login', json={'email': email, 'password': self.customer_password})
        self.bearer = {'Authorization': 'Bearer ' + auth.json['token']}
        address = dict(recipient='Test Recipient', phone='0901234567', province='Ha Noi', district='Ba Dinh',
                       ward='Phuc Xa', detail='1 Test Street')
        self.assertEqual(self.mobile.put('/api/address', headers=self.bearer, json=address).status_code, 200)
        return self.new_order()

    def new_order(self):
        response = self.mobile.post('/api/orders', headers={**self.bearer, 'Idempotency-Key': uuid.uuid4().hex},
                                    json={'items': [{'product_id': 1, 'quantity': 2}, {'product_id': 2, 'quantity': 1}]})
        self.assertEqual(response.status_code, 201)
        return response.json['id']

    def test_login_role_csrf_and_revoke_on_logout(self):
        order_id = self.checkout()
        self.assertEqual(self.create_admin().exit_code, 0)
        self.assertNotEqual(self.create_admin().exit_code, 0)
        self.assertEqual(self.web.get('/admin').location, '/admin/login')
        self.assertEqual(self.web.get(f'/admin/orders/{order_id}', headers=self.bearer).status_code, 303)
        self.assertEqual(self.web.post('/admin/login', data={}).status_code, 400)
        self.assertEqual(self.web_login('customer@example.test', self.customer_password).status_code, 401)
        self.assertEqual(self.web_login(self.email, 'Incorrect123').status_code, 401)
        login = self.web_login(self.email, self.admin_password)
        self.assertEqual(login.location, '/admin')
        for attribute in ('HttpOnly', 'SameSite=Lax', 'Secure', 'Path=/admin'):
            self.assertIn(attribute, login.headers['Set-Cookie'])
        self.assertEqual(self.web.get('/admin').headers['Cache-Control'], 'no-store')
        self.assertEqual(self.web.post('/admin/logout', data={'csrf_token': 'không hợp lệ'}).status_code, 400)
        cookie = self.web.get_cookie('animevote_admin', path='/admin').value
        self.assertEqual(self.web.post('/admin/logout', data={'csrf_token': self.csrf(self.web.get('/admin'))}).status_code, 303)
        self.web.set_cookie('animevote_admin', cookie, path='/admin')
        self.assertEqual(self.web.get('/admin').location, '/admin/login')

    def test_order_list_detail_and_api_status(self):
        order_id = self.checkout()
        self.assertEqual(self.create_admin().exit_code, 0)
        self.assertEqual(self.web_login(self.email, self.admin_password).status_code, 303)
        listing = self.web.get(f'/admin?q=%23{order_id}&status=pending')
        self.assertIn('Test Customer', listing.get_data(as_text=True))
        self.assertNotIn('1 Test Street', listing.get_data(as_text=True))
        self.assertNotIn('Test Customer', self.web.get('/admin?status=shipping').get_data(as_text=True))
        self.assertEqual(self.web.get('/admin?q=9999999999999999999').status_code, 400)
        path = f'/admin/orders/{order_id}'
        detail = self.web.get(path)
        self.assertIn('1 Test Street', detail.get_data(as_text=True))
        self.assertIn('Địa chỉ giao hàng', detail.get_data(as_text=True))
        form = {'csrf_token': self.csrf(detail), 'expected_status': 'pending', 'status': 'shipping'}
        self.assertEqual(self.web.post(path + '/status', data={**form, 'csrf_token': ''}).status_code, 400)
        self.assertEqual(self.web.post(path + '/status', data=form).status_code, 409)
        for previous, target in (('pending', 'confirmed'), ('confirmed', 'shipping'), ('shipping', 'completed')):
            result = self.web.post(path + '/status', data={**form, 'expected_status': previous, 'status': target})
            self.assertEqual(result.location, path)
            order = self.mobile.get(f'/api/orders/{order_id}', headers=self.bearer).json
            self.assertEqual(order['status'], target)
        self.assertEqual([entry['status'] for entry in order['status_history']],
                         ['pending', 'confirmed', 'shipping', 'completed'])
        self.assertNotIn('actor_user_id', order['status_history'][-1])
        completed = self.web.get(path).get_data(as_text=True)
        self.assertIn('Test Operator · #', completed)
        self.assertNotIn('Trạng thái mới', completed)

    def test_concurrent_forms_apply_only_one_stale_update(self):
        order_id = self.checkout()
        self.assertEqual(self.create_admin().exit_code, 0)
        self.web_login(self.email, self.admin_password)
        path = f'/admin/orders/{order_id}'
        csrf = self.csrf(self.web.get(path))
        cookie = self.web.get_cookie('animevote_admin', path='/admin').value

        def submit(target):
            browser = self.app.test_client()
            browser.set_cookie('animevote_admin', cookie, path='/admin')
            return browser.post(path + '/status', data={
                'csrf_token': csrf, 'expected_status': 'pending', 'status': target,
            })

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(submit, ('confirmed', 'cancelled')))
        self.assertEqual(sorted(response.status_code for response in responses), [303, 409])
        stale = next(response for response in responses if response.status_code == 409)
        self.assertIn('Đơn đã đổi trạng thái', stale.get_data(as_text=True))
        with connection(self.db) as db:
            history = db.execute('SELECT actor_user_id FROM order_status_history WHERE order_id=? ORDER BY id',
                                 (order_id,)).fetchall()
            operator = db.execute('SELECT id FROM users WHERE email=?', (self.email,)).fetchone()['id']
        self.assertEqual([entry['actor_user_id'] for entry in history], [None, operator])

    def test_pagination_and_legacy_migration(self):
        first = self.checkout()
        for _ in range(20):
            self.new_order()
        with connection(self.db) as db:
            db.execute('ALTER TABLE users DROP COLUMN role')
            db.execute('ALTER TABLE order_status_history DROP COLUMN actor_user_id')
        init_db(self.db)
        init_db(self.db)
        with connection(self.db) as db:
            self.assertEqual(db.execute('SELECT role FROM users').fetchone()['role'], 'customer')
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
        self.assertEqual(self.create_admin().exit_code, 0)
        self.web_login(self.email, self.admin_password)
        page_one = self.web.get('/admin?status=pending').get_data(as_text=True)
        page_two = self.web.get('/admin?status=pending&page=2').get_data(as_text=True)
        self.assertIn('Trang 1 / 2', page_one)
        self.assertNotIn(f'>#{first}</a>', page_one)
        self.assertIn('Trang 2 / 2', page_two)
        self.assertIn(f'>#{first}</a>', page_two)
        legacy = self.mobile.get(f'/api/orders/{first}', headers=self.bearer).json
        self.assertEqual([entry['status'] for entry in legacy['status_history']], ['pending'])

    def test_expired_revoked_or_unconfigured_session(self):
        self.assertEqual(self.create_admin().exit_code, 0)
        self.web_login(self.email, self.admin_password)
        with connection(self.db) as db:
            db.execute('UPDATE admin_sessions SET expires_at=0')
        self.assertEqual(self.web.get('/admin').location, '/admin/login')
        self.web_login(self.email, self.admin_password)
        auth = self.mobile.post('/api/auth/login', json={'email': self.email, 'password': self.admin_password})
        updated_password = 'ChangedOperator123'
        changed = self.mobile.post('/api/auth/password', headers={'Authorization': 'Bearer ' + auth.json['token']},
                                   json={'current_password': self.admin_password, 'new_password': updated_password})
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(self.web.get('/admin').location, '/admin/login')
        self.assertEqual(self.web_login(self.email, updated_password).status_code, 303)
        with connection(self.db) as db:
            db.execute("UPDATE users SET role='customer' WHERE email=?", (self.email,))
        self.assertEqual(self.web.get('/admin').location, '/admin/login')
        self.app.config['SECRET_KEY'] = None
        self.assertEqual(self.web.get('/admin').status_code, 503)
        self.assertEqual(self.mobile.get('/api/health').status_code, 200)
