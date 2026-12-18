import os, sqlite3, json
from pathlib import Path
from contextlib import contextmanager
BASE = Path(__file__).resolve().parent
DB = Path(os.environ.get('ANIMEVOTE_DB', BASE/'instance'/'anime_shop.db'))
@contextmanager
def connection(path=DB):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        with db: yield db
    finally: db.close()

def init_db(path=DB):
    catalog=json.loads((BASE/'data'/'products_catalog.json').read_text(encoding='utf-8'))
    with connection(path) as db:
        db.executescript((BASE/'schema.sql').read_text(encoding='utf-8'))
        for p in sorted(catalog,key=lambda x:x['sort_order']):
            db.execute('INSERT INTO anime(title) VALUES (?) ON CONFLICT(title) DO NOTHING',(p['anime_title'],))
            aid=db.execute('SELECT id FROM anime WHERE title=?',(p['anime_title'],)).fetchone()[0]
            db.execute('INSERT INTO products(id,anime_id,name,category,price_vnd,image_url,sort_order) VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING',(p['id'],aid,p['name'],p['category'],p['price_vnd'],p.get('image_url'),p['sort_order']))
