"""Create a repeatable, isolated customer-and-admin final-project demo database."""

import json
import secrets
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import click

from database import connection, init_db
from service import check_password, hash_password


SERVER = Path(__file__).resolve().parent
DATABASE = (SERVER / 'instance' / 'animevote-btl-demo.sqlite3').resolve()
ZONE = ZoneInfo('Asia/Ho_Chi_Minh')
ADMIN_EMAIL = 'admin-preview@example.test'
CUSTOMER_EMAIL = 'customer-1@example.test'
VOTE_TOTALS = (
    ('Naruto', 36),
    ('One Piece', 30),
    ('Demon Slayer: Kimetsu no Yaiba', 26),
    ('Jujutsu Kaisen', 22),
    ('Attack on Titan', 22),
    ('Haikyu!!', 12),
    ('Doraemon', 9),
    ('Spirited Away', 7),
    ('Detective Conan', 6),
    ('My Hero Academia', 5),
    ('Pokémon', 3),
    ('Sakamoto Days', 2),
)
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
FEATURED_PRODUCT_IDS = (54, 51, 19, 32, 28, 55, 23, 56)
ORDER_BUCKETS = (
    (0, ('pending', 'confirmed', 'shipping', 'completed')),
    (1, (
        'pending', 'confirmed', 'shipping', 'completed', 'cancelled', 'pending',
        'confirmed', 'pending', 'confirmed', 'shipping', 'completed', 'completed',
    )),
    (7, (
        'confirmed', 'pending', 'shipping', 'completed', 'cancelled', 'pending',
        'confirmed', 'shipping', 'completed', 'completed', 'cancelled', 'pending',
        'confirmed', 'shipping', 'completed', 'cancelled',
    )),
    (30, (
        'shipping', 'pending', 'confirmed', 'completed', 'shipping', 'completed',
        'cancelled', 'cancelled',
    )),
)


def timestamp(value):
    return value.astimezone(ZoneInfo('UTC')).strftime('%Y-%m-%d %H:%M:%S')


def customer_order_specs(now_local):
    specs = []
    customers_per_bucket = (0, 4, 0, 4)
    for bucket, ((first_age, statuses), first_customer) in enumerate(
            zip(ORDER_BUCKETS, customers_per_bucket)):
        for index, status in enumerate(statuses):
            customer_index = (first_customer + index) % len(CUSTOMERS)
            if bucket == 0:
                age = first_age
            elif bucket == 1:
                age = first_age + (index * 5) % 6
            elif bucket == 2:
                age = first_age + (index * 7) % 23
            else:
                age = first_age + (index * 3) % 15
            if age == 0:
                created = now_local - timedelta(minutes=12 + 11 * index)
            else:
                created = datetime.combine(
                    now_local.date() - timedelta(days=age),
                    datetime.min.time(), ZONE,
                ) + timedelta(hours=9 + index % 9, minutes=index * 7 % 60)
            specs.append((customer_index, status, created))
    return specs


def load_demo_passwords(database):
    path = database.with_name('animevote-btl-logins.json')
    fields = ('admin_password', 'customer_password', 'sample_customer_password')
    try:
        if not path.exists():
            with path.open('x', encoding='utf-8') as output:
                json.dump({field: secrets.token_urlsafe(18) for field in fields}, output, indent=2)
                output.write('\n')
        passwords = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise click.ClickException(f'Không thể đọc hoặc tạo mật khẩu demo tại {path}.') from error

    if not isinstance(passwords, dict) or any(
        not isinstance(value := passwords.get(field), str) or not 8 <= len(value) <= 128
        for field in fields
    ):
        raise click.ClickException(f'{path.name} cần có {", ".join(fields)}, mỗi mật khẩu từ 8 đến 128 ký tự.')
    return passwords


def ensure_demo_login(db, *, email, password, role, name, phone='', previous_email=None):
    accounts = db.execute(
        'SELECT id,email,role,password_hash FROM users WHERE email IN (?,?)',
        (email, previous_email),
    ).fetchall()
    if not accounts:
        return db.execute(
            'INSERT INTO users(name,email,password_hash,role,phone) VALUES(?,?,?,?,?)',
            (name, email, hash_password(password), role, phone),
        ).lastrowid
    if len(accounts) != 1 or accounts[0]['role'] != role:
        raise click.ClickException(f'Tài khoản demo {email} xung đột với dữ liệu hiện tại.')

    account = accounts[0]
    password_current = check_password(password, account['password_hash'])
    if account['email'] != email or not password_current:
        db.execute('UPDATE users SET email=?,password_hash=? WHERE id=?',
                   (email, account['password_hash'] if password_current else hash_password(password),
                    account['id']))
    if not password_current:
        db.execute('DELETE FROM sessions WHERE user_id=?', (account['id'],))
        db.execute('DELETE FROM admin_sessions WHERE user_id=?', (account['id'],))
    return account['id']


def seed(database=DATABASE, *, keep_data=False):
    database = Path(database).expanduser().resolve()
    if database != DATABASE:
        raise click.ClickException(
            f'Chỉ cho phép database bảo vệ đã đặt trước tại {DATABASE}'
        )

    if database.exists():
        try:
            with closing(sqlite3.connect(f'{database.as_uri()}?mode=ro', uri=True)) as existing:
                marker = existing.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='demo_btl_state'"
                ).fetchone()
                if marker is None:
                    tables = {row[0] for row in existing.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )}
                    for table in tables & {
                        'users', 'sessions', 'admin_sessions', 'votes', 'addresses', 'orders',
                        'order_items', 'order_status_history', 'carts', 'cart_items',
                        'idempotency_keys',
                    }:
                        if existing.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone():
                            raise click.ClickException(
                                'SQLite đích có dữ liệu chưa đánh dấu seed. Giữ nguyên dữ liệu.'
                            )
        except sqlite3.Error as error:
            raise click.ClickException('SQLite bảo vệ hiện tại không đọc được.') from error

    init_db(database)
    now_local = datetime.now(ZONE)
    with connection(database) as db:
        db.execute('BEGIN IMMEDIATE')
        passwords = load_demo_passwords(database)
        db.execute('''CREATE TABLE IF NOT EXISTS demo_btl_state(
            dataset TEXT PRIMARY KEY,
            seeded_at TEXT NOT NULL,
            created_local_date TEXT NOT NULL
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS demo_btl_votes(
            dataset TEXT NOT NULL,
            ordinal INTEGER NOT NULL,
            vote_id INTEGER NOT NULL UNIQUE REFERENCES votes(id) ON DELETE CASCADE,
            PRIMARY KEY(dataset,ordinal)
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS demo_btl_orders(
            ordinal INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id) ON DELETE CASCADE
        )''')

        admin_id = ensure_demo_login(
            db, email=ADMIN_EMAIL, previous_email='admin.btl@example.test',
            password=passwords['admin_password'], role='admin', name='Admin BTL',
        )
        primary_id = ensure_demo_login(
            db, email=CUSTOMER_EMAIL, previous_email='demo.btl.customer01@example.test',
            password=passwords['customer_password'], role='customer', name=CUSTOMERS[0][0], phone=CUSTOMERS[0][1],
        )
        customer_ids = [primary_id]
        for index, (name, phone) in enumerate(CUSTOMERS[1:], start=2):
            user_id = ensure_demo_login(
                db, email=f'demo.btl.customer{index:02d}@example.test',
                password=passwords['sample_customer_password'], role='customer', name=name, phone=phone,
            )
            customer_ids.append(user_id)
        if keep_data and db.execute(
            "SELECT 1 FROM demo_btl_state WHERE dataset='btl-v1'"
        ).fetchone():
            click.echo(f'Existing BTL demo data retained at {database}')
            return

        for index, (user_id, (name, phone)) in enumerate(zip(customer_ids, CUSTOMERS)):
            db.execute('''INSERT INTO addresses(
                          user_id,recipient,phone,province,district,ward,detail,is_default)
                          VALUES(?,?,?,?,?,?,?,1) ON CONFLICT(user_id) DO UPDATE SET
                          recipient=excluded.recipient,phone=excluded.phone,
                          province=excluded.province,district=excluded.district,
                          ward=excluded.ward,detail=excluded.detail,is_default=1''',
                       (user_id, name, phone, 'Thành phố Hồ Chí Minh',
                        ('Quận 1', 'Quận 3', 'Bình Thạnh', 'Thủ Đức')[index % 4],
                        ('Bến Nghé', 'Phường 7', 'Phường 12', 'Linh Trung')[index % 4],
                        f'{12 + index} Đường Hoa Anh Đào'))
            db.execute('INSERT OR IGNORE INTO carts(user_id) VALUES(?)', (user_id,))

        products = db.execute(
            'SELECT id,name,price_vnd,sort_order FROM products ORDER BY sort_order,id'
        ).fetchall()
        product_by_id = {item['id']: item for item in products}
        if any(product_id not in product_by_id for product_id in FEATURED_PRODUCT_IDS):
            raise click.ClickException('Không đủ sản phẩm trong catalog của database BTL.')
        anime_ids = {row['title']: row['id'] for row in db.execute('SELECT id,title FROM anime')}
        if any(name not in anime_ids for name, _ in VOTE_TOTALS):
            raise click.ClickException('Catalog anime BTL thiếu một tựa bình chọn.')

        db.execute('UPDATE products SET sort_order=sort_order+1000')
        featured_products = set(FEATURED_PRODUCT_IDS)
        position = 9
        for product in products:
            if product['id'] in featured_products:
                continue
            db.execute('UPDATE products SET sort_order=? WHERE id=?', (position, product['id']))
            position += 1
        for position, product_id in enumerate(FEATURED_PRODUCT_IDS, start=1):
            db.execute('UPDATE products SET sort_order=? WHERE id=?', (position, product_id))

        prepared_votes = []
        sample_index = 0
        for anime_index, (title, total) in enumerate(VOTE_TOTALS):
            for index in range(total):
                if sample_index < 6:
                    voter = 0
                    age_days = (sample_index + 1) * 2
                else:
                    voter = 1 + ((sample_index * 5 + anime_index) % (len(CUSTOMERS) - 1))
                    age_days = 1 + ((sample_index * 11 + anime_index * 3) % 14)
                created = datetime.combine(
                    now_local.date() - timedelta(days=age_days),
                    datetime.min.time(), ZONE,
                ) + timedelta(hours=10 + sample_index % 9, minutes=sample_index * 3 % 60)
                prepared_votes.append((
                    sample_index, customer_ids[voter], anime_ids[title], timestamp(created),
                ))
                sample_index += 1

        vote_markers = {row['ordinal']: row['vote_id'] for row in db.execute(
            "SELECT ordinal,vote_id FROM demo_btl_votes WHERE dataset='votes-v1'")}
        for ordinal, user_id, anime_id, created_at in prepared_votes:
            vote_id = vote_markers.get(ordinal)
            if vote_id is None:
                cursor = db.execute(
                    'INSERT INTO votes(user_id,anime_id,created_at) VALUES(?,?,?)',
                    (user_id, anime_id, created_at),
                )
                db.execute("INSERT INTO demo_btl_votes(dataset,ordinal,vote_id) "
                           "VALUES('votes-v1',?,?)", (ordinal, cursor.lastrowid))
            else:
                db.execute('UPDATE votes SET user_id=?,anime_id=?,created_at=? WHERE id=?',
                           (user_id, anime_id, created_at, vote_id))

        excess_votes = sorted(set(vote_markers) - set(range(len(prepared_votes))))
        for ordinal in excess_votes:
            vote_id = vote_markers[ordinal]
            db.execute('DELETE FROM votes WHERE id=?', (vote_id,))
            db.execute("DELETE FROM demo_btl_votes WHERE dataset='votes-v1' AND ordinal=?",
                       (ordinal,))

        order_markers = {row['ordinal']: row['order_id'] for row in db.execute(
            'SELECT ordinal,order_id FROM demo_btl_orders')}
        specs = customer_order_specs(now_local)
        for ordinal, (customer_index, status, created) in enumerate(specs):
            user_id = customer_ids[customer_index]
            customer_name, phone = CUSTOMERS[customer_index]
            product_ids = (FEATURED_PRODUCT_IDS[0], FEATURED_PRODUCT_IDS[1]) \
                if customer_index == 0 and status == 'completed' else (
                    FEATURED_PRODUCT_IDS[ordinal % len(FEATURED_PRODUCT_IDS)],
                )
            quantities = (
                (1, 2) if customer_index == 0 and status == 'completed' else
                (1 + ordinal % 3,)
            )
            address = {
                'recipient': customer_name,
                'phone': phone,
                'province': 'Thành phố Hồ Chí Minh',
                'district': ('Quận 1', 'Quận 3', 'Bình Thạnh', 'Thủ Đức')[customer_index % 4],
                'ward': ('Bến Nghé', 'Phường 7', 'Phường 12', 'Linh Trung')[customer_index % 4],
                'detail': f'{12 + customer_index} Đường Hoa Anh Đào',
            }
            created_at = timestamp(created)
            first_product = product_by_id[product_ids[0]]
            order_id = order_markers.get(ordinal)
            if order_id is None:
                cursor = db.execute('''INSERT INTO orders(
                    user_id,product_id,quantity,unit_price_vnd,status,address_snapshot,created_at
                    ) VALUES(?,?,?,?,?,?,?)''',
                    (user_id, product_ids[0], quantities[0], first_product['price_vnd'],
                     status, json.dumps(address, ensure_ascii=False), created_at))
                order_id = cursor.lastrowid
                db.execute('INSERT INTO demo_btl_orders(ordinal,order_id) VALUES(?,?)',
                           (ordinal, order_id))
            else:
                db.execute('DELETE FROM order_status_history WHERE order_id=?', (order_id,))
                db.execute('DELETE FROM order_items WHERE order_id=?', (order_id,))
                db.execute('''UPDATE orders SET user_id=?,product_id=?,quantity=?,unit_price_vnd=?,
                              status=?,address_snapshot=?,created_at=? WHERE id=?''',
                           (user_id, product_ids[0], quantities[0], first_product['price_vnd'],
                            status, json.dumps(address, ensure_ascii=False), created_at, order_id))

            items = [(order_id, product_id, product_by_id[product_id]['name'], quantity,
                      product_by_id[product_id]['price_vnd'])
                     for product_id, quantity in zip(product_ids, quantities)]
            db.executemany('''INSERT INTO order_items(
                order_id,product_id,product_name,quantity,unit_price_vnd
                ) VALUES(?,?,?,?,?)''', items)
            history = {
                'pending': ('pending',),
                'confirmed': ('pending', 'confirmed'),
                'shipping': ('pending', 'confirmed', 'shipping'),
                'completed': ('pending', 'confirmed', 'shipping', 'completed'),
                'cancelled': ('pending', 'cancelled'),
            }[status]
            for transition_index, historical_status in enumerate(history):
                db.execute('''INSERT INTO order_status_history(
                    order_id,status,created_at,actor_user_id) VALUES(?,?,?,?)''',
                    (order_id, historical_status,
                     timestamp(created + timedelta(minutes=transition_index * 18)),
                     None if transition_index == 0 else admin_id))

        for excess in sorted(set(order_markers) - set(range(len(specs)))):
            order_id = order_markers[excess]
            db.execute('DELETE FROM orders WHERE id=?', (order_id,))
            db.execute('DELETE FROM demo_btl_orders WHERE ordinal=?', (excess,))

        customer_placeholders = ','.join('?' for _ in customer_ids)
        db.execute(f'DELETE FROM cart_items WHERE user_id IN ({customer_placeholders})',
                   customer_ids)
        db.execute('INSERT INTO cart_items(user_id,product_id,quantity) VALUES(?,?,?)',
                   (primary_id, 54, 1))
        db.execute('INSERT INTO cart_items(user_id,product_id,quantity) VALUES(?,?,?)',
                   (primary_id, 51, 2))

        db.execute("INSERT INTO demo_btl_state(dataset,seeded_at,created_local_date) "
                   "VALUES('btl-v1',?,?) ON CONFLICT(dataset) DO UPDATE SET "
                   'seeded_at=excluded.seeded_at,created_local_date=excluded.created_local_date',
                   (timestamp(now_local), now_local.date().isoformat()))

    click.echo(f'Separate BTL demo database seeded at {database}')
    click.echo('40 demo orders | 8 sample customers | 180 managed votes | 5 statuses')
    click.echo(f'Demo admin email: {ADMIN_EMAIL}')


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(description='Seed AnimeVote final-project demo data')
    parser.add_argument('--database', type=Path, default=DATABASE,
                        help='Only the dedicated Server/instance/animevote-btl-demo.sqlite3 is accepted')
    parser.add_argument('--keep-data', action='store_true',
                        help='Keep existing demo activity and apply the default demo logins')
    options = parser.parse_args(argv)
    try:
        seed(options.database, keep_data=options.keep_data)
    except click.ClickException as error:
        print(error.format_message(), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
