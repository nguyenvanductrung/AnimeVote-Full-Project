"""Transactional cart, checkout and order lifecycle operations."""
import hashlib
import hmac
import json
import os
import re
from service import require, integer, rows, string

ORDER_TRANSITIONS = {
    'pending': ('confirmed', 'cancelled'),
    'confirmed': ('shipping', 'cancelled'),
    'shipping': ('completed',),
}


def idempotent(db, uid, operation, key, body, action):
    require(isinstance(key, str) and bool(re.fullmatch(r'[A-Za-z0-9_-]{16,128}', key)),
            'Thiếu hoặc sai khóa yêu cầu')
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':'),
                                      ensure_ascii=False).encode()).hexdigest()
    db.execute('BEGIN IMMEDIATE')
    previous = db.execute('SELECT * FROM idempotency_keys WHERE user_id=? AND operation=? AND key=?',
                          (uid, operation, key)).fetchone()
    if previous:
        require(hmac.compare_digest(previous['request_hash'], digest),
                'Khóa yêu cầu đã được dùng với dữ liệu khác', 409)
        return json.loads(previous['response']), previous['status']
    result, status = action()
    db.execute('INSERT INTO idempotency_keys VALUES(?,?,?,?,?,?)',
               (uid, operation, key, digest, json.dumps(result, ensure_ascii=False), status))
    return result, status


def order_detail(db, oid, uid=None):
    sql = 'SELECT * FROM orders WHERE id=?'
    args = [oid]
    if uid is not None:
        sql += ' AND user_id=?'
        args.append(uid)
    row = db.execute(sql, args).fetchone()
    require(row is not None, 'Không tìm thấy đơn hàng', 404)
    items = rows(db, 'SELECT product_id,product_name,quantity,unit_price_vnd FROM order_items WHERE order_id=? ORDER BY product_id', (oid,))
    result = dict(row)
    result.pop('user_id')
    result['items'] = items
    result['total_price_vnd'] = sum(i['quantity'] * i['unit_price_vnd'] for i in items)
    result['product_name'] = items[0]['product_name'] if items else ''
    snapshot = row['address_snapshot']
    try:
        decoded = json.loads(snapshot)
    except (ValueError, TypeError):
        decoded = None
    result['address_snapshot'] = decoded if isinstance(decoded, dict) else None
    result['legacy_address'] = snapshot if result['address_snapshot'] is None else ''
    result['status_history'] = rows(db, 'SELECT status,created_at FROM order_status_history WHERE order_id=? ORDER BY id', (oid,))
    return result


def change_order_status(db, oid, target, actor_id, expected_status=None):
    db.execute('BEGIN IMMEDIATE')
    admin = db.execute("SELECT 1 FROM users WHERE id=? AND role='admin'", (actor_id,)).fetchone()
    require(admin is not None, 'Không có quyền quản trị', 403)
    order = db.execute('SELECT status FROM orders WHERE id=?', (oid,)).fetchone()
    require(order is not None, 'Không tìm thấy đơn hàng', 404)
    current = order['status']
    require(expected_status is None or current == expected_status,
            'Đơn đã đổi trạng thái. Kiểm tra thông tin mới rồi thử lại.', 409)
    require(target in ORDER_TRANSITIONS.get(current, ()), 'Chuyển trạng thái không hợp lệ', 409)
    db.execute('UPDATE orders SET status=? WHERE id=?', (target, oid))
    db.execute('INSERT INTO order_status_history(order_id,status,actor_user_id) VALUES(?,?,?)',
               (oid, target, actor_id))


def is_commerce(method, path):
    return (path in ('/api/cart', '/api/orders', '/api/orders/latest') or
            bool(re.fullmatch(r'/api/(?:orders/\d+(?:/cancel)?|admin/orders/\d+/status)', path)))


def commerce(db, method, path, body, uid, key, admin_key):
    if path == '/api/cart' and method == 'GET':
        items = rows(db, 'SELECT p.id AS product_id,p.name,p.price_vnd,c.quantity FROM cart_items c JOIN products p ON p.id=c.product_id WHERE c.user_id=? ORDER BY p.id', (uid,))
        return {'items': items, 'total_price_vnd': sum(i['quantity'] * i['price_vnd'] for i in items)}, 200
    if path == '/api/cart' and method == 'PUT':
        pid = integer(body, 'product_id')
        quantity = integer(body, 'quantity', 0, 99)
        db.execute('BEGIN IMMEDIATE')
        require(db.execute('SELECT 1 FROM products WHERE id=?', (pid,)).fetchone(), 'Không tìm thấy sản phẩm', 404)
        db.execute('INSERT OR IGNORE INTO carts VALUES(?)', (uid,))
        if quantity:
            db.execute('INSERT INTO cart_items VALUES(?,?,?) ON CONFLICT(user_id,product_id) DO UPDATE SET quantity=excluded.quantity', (uid, pid, quantity))
        else:
            db.execute('DELETE FROM cart_items WHERE user_id=? AND product_id=?', (uid, pid))
        return {'message': 'Đã cập nhật giỏ hàng'}, 200
    if path == '/api/orders' and method == 'POST':
        def checkout():
            raw = body.get('items')
            require(isinstance(raw, list) and 1 <= len(raw) <= 100, 'Giỏ hàng không hợp lệ')
            address = db.execute('SELECT * FROM addresses WHERE user_id=?', (uid,)).fetchone()
            require(address is not None, 'Vui lòng lưu địa chỉ giao hàng')
            require(all(str(address[k]).strip() for k in ('recipient','phone','province','district','ward','detail'))
                    and bool(re.fullmatch(r'[+0-9 .()-]{8,20}', address['phone'])), 'Địa chỉ giao hàng không hợp lệ')
            items = []
            seen = set()
            for item in raw:
                require(isinstance(item, dict), 'Sản phẩm không hợp lệ')
                pid, quantity = integer(item, 'product_id'), integer(item, 'quantity', 1, 99)
                require(pid not in seen, 'Sản phẩm bị trùng')
                seen.add(pid)
                p = db.execute('SELECT * FROM products WHERE id=?', (pid,)).fetchone()
                require(p is not None, 'Không tìm thấy sản phẩm', 404)
                items.append((pid, p['name'], quantity, p['price_vnd']))
            pid, _, quantity, price = items[0]
            snapshot = json.dumps({k: address[k] for k in ('recipient','phone','province','district','ward','detail')}, ensure_ascii=False)
            oid = db.execute('INSERT INTO orders(user_id,product_id,quantity,unit_price_vnd,address_snapshot) VALUES(?,?,?,?,?)',
                             (uid, pid, quantity, price, snapshot)).lastrowid
            db.executemany('INSERT INTO order_items VALUES(?,?,?,?,?)', [(oid, *i) for i in items])
            db.execute('INSERT INTO order_status_history(order_id,status) VALUES(?,?)', (oid, 'pending'))
            for pid, _, quantity, _ in items:
                db.execute('DELETE FROM cart_items WHERE user_id=? AND product_id=? AND quantity<=?', (uid, pid, quantity))
                db.execute('UPDATE cart_items SET quantity=quantity-? WHERE user_id=? AND product_id=?', (quantity, uid, pid))
            return order_detail(db, oid, uid), 201
        return idempotent(db, uid, 'orders', key, body, checkout)
    if path == '/api/orders' and method == 'GET':
        return [order_detail(db, r['id'], uid) for r in db.execute('SELECT id FROM orders WHERE user_id=? ORDER BY id DESC', (uid,)).fetchall()], 200
    if path == '/api/orders/latest' and method == 'GET':
        row = db.execute('SELECT id FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 1', (uid,)).fetchone()
        return {'order': order_detail(db, row['id'], uid) if row else None}, 200
    match = re.fullmatch(r'/api/orders/(\d+)(/cancel)?', path)
    if match and method == 'GET' and not match[2]:
        return order_detail(db, int(match[1]), uid), 200
    if match and method == 'POST' and match[2]:
        db.execute('BEGIN IMMEDIATE')
        oid = int(match[1])
        current = order_detail(db, oid, uid)['status']
        require(current in ('pending', 'confirmed'), 'Không thể hủy đơn ở trạng thái này', 409)
        db.execute("UPDATE orders SET status='cancelled' WHERE id=?", (oid,))
        db.execute("INSERT INTO order_status_history(order_id,status,actor_user_id) VALUES(?,'cancelled',?)",
                   (oid, uid))
        return order_detail(db, oid, uid), 200
    match = re.fullmatch(r'/api/admin/orders/(\d+)/status', path)
    if match and method == 'PUT':
        secret = os.environ.get('ANIMEVOTE_ADMIN_KEY', '')
        require(bool(secret) and hmac.compare_digest(secret.encode(), admin_key.encode()),
                'Không có quyền quản trị', 403)
        target = string(body, 'status')
        oid = int(match[1])
        change_order_status(db, oid, target, uid)
        return order_detail(db, oid), 200
    require(False, 'Không tìm thấy API', 404)
