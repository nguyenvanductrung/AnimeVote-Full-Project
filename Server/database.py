import os, sqlite3, json
from pathlib import Path
from contextlib import contextmanager
BASE = Path(__file__).resolve().parent
DB = Path(os.environ.get('ANIMEVOTE_DB', BASE/'instance'/'anime_shop.db'))

@contextmanager
def connection(path=DB):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        with db:
            yield db
    finally:
        db.close()

def init_db(path=DB):
    catalog = json.loads((BASE/'data'/'products_catalog.json').read_text(encoding='utf-8'))
    schema = (BASE/'schema.sql').read_text(encoding='utf-8')
    with connection(path) as db:
        db.executescript(schema)
        # Rebuild the legacy status constraint while retaining order IDs and snapshots.
        sql = db.execute("SELECT sql FROM sqlite_master WHERE name='orders'").fetchone()[0]
        if "'confirmed'" not in sql:
            db.execute('PRAGMA foreign_keys=OFF')
            db.execute('BEGIN IMMEDIATE')
            definition = next(s for s in schema.split(';') if 'CREATE TABLE IF NOT EXISTS orders(' in s)
            db.execute(definition.replace('IF NOT EXISTS orders(', 'orders_new('))
            db.execute('INSERT INTO orders_new SELECT * FROM orders')
            db.execute('DROP TABLE orders')
            db.execute('ALTER TABLE orders_new RENAME TO orders')
            db.execute('CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id)')
            db.execute('CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status,id)')
            db.commit()
            db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        admin_session_columns = {column['name'] for column in db.execute('PRAGMA table_info(admin_sessions)')}
        if 'session_kind' not in admin_session_columns:
            db.execute("ALTER TABLE admin_sessions ADD COLUMN session_kind TEXT NOT NULL DEFAULT 'web' "
                       "CHECK(session_kind IN ('web','android'))")
        user_columns = {column['name'] for column in db.execute('PRAGMA table_info(users)')}
        if 'role' not in user_columns:
            db.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'customer' "
                       "CHECK(role IN ('customer','admin'))")
        history_columns = {column['name'] for column in db.execute('PRAGMA table_info(order_status_history)')}
        if 'actor_user_id' not in history_columns:
            db.execute('ALTER TABLE order_status_history ADD COLUMN actor_user_id INTEGER '
                       'REFERENCES users(id) ON DELETE SET NULL')
        db.execute('INSERT OR IGNORE INTO order_items SELECT o.id,o.product_id,p.name,o.quantity,o.unit_price_vnd FROM orders o JOIN products p ON p.id=o.product_id')
        db.execute('INSERT INTO order_status_history(order_id,status,created_at) SELECT id,status,created_at FROM orders o WHERE NOT EXISTS(SELECT 1 FROM order_status_history h WHERE h.order_id=o.id)')
        for p in sorted(catalog, key=lambda x:x['sort_order']):
            db.execute('INSERT INTO anime(title) VALUES (?) ON CONFLICT(title) DO NOTHING', (p['anime_title'],))
            aid = db.execute('SELECT id FROM anime WHERE title=?', (p['anime_title'],)).fetchone()[0]
            db.execute('INSERT INTO products(id,anime_id,name,category,price_vnd,image_url,sort_order) VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING', (p['id'],aid,p['name'],p['category'],p['price_vnd'],p.get('image_url'),p['sort_order']))
