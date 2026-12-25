"""Repeatable sample orders for an explicitly selected demo database."""

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import click

from database import connection, init_db
from service import ApiError, hash_password, password, string


CUSTOMERS = (
    ('Nguyễn Minh Anh', '0901000001'),
    ('Trần Gia Huy', '0901000002'),
    ('Lê Khánh Linh', '0901000003'),
    ('Phạm Đức Minh', '0901000004'),
    ('Võ Hoài An', '0901000005'),
    ('Đặng Tuấn Kiệt', '0901000006'),
    ('Bùi Ngọc Hà', '0901000007'),
    ('Đỗ Quang Vinh', '0901000008'),
)
STATUSES = ('pending',) * 8 + ('confirmed',) * 8 + ('shipping',) * 8 + \
    ('completed',) * 10 + ('cancelled',) * 6
ZONE = ZoneInfo('Asia/Ho_Chi_Minh')


def timestamp(value):
    return value.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')


def status_path(status, ordinal):
    if status == 'pending':
        return ('pending',)
    if status == 'confirmed':
        return ('pending', 'confirmed')
    if status == 'shipping':
        return ('pending', 'confirmed', 'shipping')
    if status == 'completed':
        return ('pending', 'confirmed', 'shipping', 'completed')
    return ('pending', 'cancelled') if ordinal % 2 == 0 else (
        'pending', 'confirmed', 'cancelled')


def sample_created_at(now_local, ordinal):
    if ordinal < 2:
        return now_local - timedelta(minutes=20 * (ordinal + 1))
    days_ago = 1 + ((ordinal * 7) % 45)
    local_day = now_local.date() - timedelta(days=days_ago)
    return datetime.combine(local_day, datetime.min.time(), ZONE) + timedelta(
        hours=8 + ordinal % 9, minutes=(ordinal * 11) % 60)


def seed_demo_database(database, admin_email='admin.demo@example.test'):
    """Seed stable sample rows without touching the configured app database."""
    database = Path(database).expanduser().resolve()
    admin_email = string({'email': admin_email}, 'email', 254).lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', admin_email):
        raise click.ClickException('Email quản trị demo không hợp lệ.')

    init_db(database)
    with connection(database) as db:
        admin = db.execute('SELECT id,role FROM users WHERE email=?', (admin_email,)).fetchone()
    if admin is not None and admin['role'] != 'admin':
        raise click.ClickException('Email quản trị demo đã thuộc tài khoản không có quyền admin.')
    supplied_password = None
    if admin is None:
        try:
            supplied_password = password({
                'password': click.prompt('Mật khẩu admin demo', hide_input=True,
                                         confirmation_prompt=True),
            })
        except ApiError as exc:
            raise click.ClickException(exc.message) from exc

    now_local = datetime.now(ZONE)
    with connection(database) as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('''CREATE TABLE IF NOT EXISTS demo_seed_orders(
            dataset TEXT NOT NULL,
            ordinal INTEGER NOT NULL,
            order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id) ON DELETE CASCADE,
            PRIMARY KEY(dataset,ordinal)
        )''')
        if supplied_password is not None:
            db.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,'admin')",
                       ('Admin Demo', admin_email, hash_password(supplied_password)))
        admin_id = db.execute('SELECT id FROM users WHERE email=? AND role=\'admin\'',
                              (admin_email,)).fetchone()['id']

        for ordinal, (name, phone) in enumerate(CUSTOMERS):
            email = f'demo.customer{ordinal + 1:02d}@example.test'
            db.execute('''INSERT OR IGNORE INTO users(name,email,password_hash,phone)
                          VALUES(?,?,?,?)''',
                       (name, email, hash_password('DemoCustomer123'), phone))

        products = db.execute('''SELECT id,name,price_vnd FROM products
                                 ORDER BY sort_order,id''').fetchall()
        if not products:
            raise click.ClickException('Database không có catalog sản phẩm để tạo đơn demo.')

        for ordinal, status in enumerate(STATUSES):
            customer_email = f'demo.customer{ordinal % len(CUSTOMERS) + 1:02d}@example.test'
            customer = db.execute('SELECT id,name,phone FROM users WHERE email=?',
                                  (customer_email,)).fetchone()
            address = {
                'recipient': customer['name'], 'phone': customer['phone'],
                'province': 'Thành phố Hồ Chí Minh', 'district':
                    ('Quận 1', 'Quận 3', 'Bình Thạnh', 'Thủ Đức')[ordinal % 4],
                'ward': ('Bến Nghé', 'Phường 7', 'Phường 12', 'Linh Trung')[ordinal % 4],
                'detail': f'{12 + ordinal} Đường Hoa Anh Đào',
            }
            item_count = 1 + ordinal % 3
            chosen = [products[(ordinal * 3 + offset * 7) % len(products)]
                      for offset in range(item_count)]
            created = sample_created_at(now_local, ordinal)
            created_utc = timestamp(created)
            existing = db.execute('''SELECT order_id FROM demo_seed_orders
                                     WHERE dataset='orders-v1' AND ordinal=?''',
                                  (ordinal,)).fetchone()
            if existing is None:
                cursor = db.execute('''INSERT INTO orders(
                    user_id,product_id,quantity,unit_price_vnd,status,address_snapshot,created_at
                    ) VALUES(?,?,?,?,?,?,?)''',
                    (customer['id'], chosen[0]['id'], 1 + ordinal % 3,
                     chosen[0]['price_vnd'], status,
                     json.dumps(address, ensure_ascii=False), created_utc))
                order_id = cursor.lastrowid
                db.execute('INSERT INTO demo_seed_orders(dataset,ordinal,order_id) VALUES(?,?,?)',
                           ('orders-v1', ordinal, order_id))
            else:
                order_id = existing['order_id']
                db.execute('DELETE FROM order_status_history WHERE order_id=?', (order_id,))
                db.execute('DELETE FROM order_items WHERE order_id=?', (order_id,))
                db.execute('''UPDATE orders SET user_id=?,product_id=?,quantity=?,unit_price_vnd=?,
                              status=?,address_snapshot=?,created_at=? WHERE id=?''',
                           (customer['id'], chosen[0]['id'], 1 + ordinal % 3,
                            chosen[0]['price_vnd'], status,
                            json.dumps(address, ensure_ascii=False), created_utc, order_id))

            for item_index, product in enumerate(chosen):
                db.execute('''INSERT INTO order_items(
                    order_id,product_id,product_name,quantity,unit_price_vnd
                    ) VALUES(?,?,?,?,?)''',
                    (order_id, product['id'], product['name'],
                     1 + (ordinal + item_index) % 3, product['price_vnd']))

            for history_index, history_status in enumerate(status_path(status, ordinal)):
                event_time = created + timedelta(minutes=history_index * 8)
                actor_id = None if history_index == 0 else admin_id
                db.execute('''INSERT INTO order_status_history(
                    order_id,status,created_at,actor_user_id) VALUES(?,?,?,?)''',
                    (order_id, history_status, timestamp(event_time), actor_id))

    click.echo(f'Demo data ready at {database}')
    click.echo('40 orders | 8 sample customers | 5 statuses')
    click.echo(f'Demo admin email: {admin_email}')
