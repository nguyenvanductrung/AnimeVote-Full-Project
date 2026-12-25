"""Bearer-token API for Android administrators."""

import re
import secrets
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

from commerce import ORDER_TRANSITIONS, change_order_status, order_detail
from database import connection
from service import ApiError, check_password, hash_password, password, string, token_hash

API_PREFIX = '/api/admin/v1'
SESSION_SECONDS = 8 * 60 * 60
PAGE_SIZE = 20
STATUS_LABELS = {
    'pending': 'Chờ xác nhận',
    'confirmed': 'Đã xác nhận',
    'shipping': 'Đang giao',
    'completed': 'Hoàn thành',
    'cancelled': 'Đã hủy',
}
PERIOD_DAYS = {'today': 1, 'last_7_days': 7, 'last_30_days': 30}
MAX_SQLITE_ID = 2**63 - 1


def utc_sql_timestamp(value):
    return value.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')


def utc_iso_timestamp(value):
    return value.astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def period_bounds(period, now=None):
    days = PERIOD_DAYS.get(period)
    if days is None:
        raise ApiError(400, 'Khoảng thời gian không hợp lệ.')
    now = now or datetime.now(timezone.utc)
    local_now = now.astimezone(ZoneInfo('Asia/Ho_Chi_Minh'))
    today = local_now.date()
    local_start = datetime.combine(today - timedelta(days=days - 1),
                                    datetime.min.time(), ZoneInfo('Asia/Ho_Chi_Minh'))
    local_end = datetime.combine(today + timedelta(days=1),
                                  datetime.min.time(), ZoneInfo('Asia/Ho_Chi_Minh'))
    return utc_sql_timestamp(local_start), utc_sql_timestamp(local_end)


def order_summary_rows(db, where, args, limit=5, offset=0):
    return [dict(row) for row in db.execute('''
        SELECT o.id, o.status, o.created_at, u.name AS customer,
               COALESCE((SELECT SUM(i.quantity*i.unit_price_vnd)
                         FROM order_items i WHERE i.order_id=o.id), 0) AS total_price_vnd
        FROM orders o JOIN users u ON u.id=o.user_id
    ''' + where + ' ORDER BY o.id DESC LIMIT ? OFFSET ?',
                          (*args, limit, offset)).fetchall()]


def all_orders_count(db, status):
    return db.execute('SELECT COUNT(*) FROM orders WHERE status=?', (status,)).fetchone()[0]


def dashboard(db, period):
    start, end = period_bounds(period)
    counts = {status: 0 for status in STATUS_LABELS}
    grouped = db.execute('''
        SELECT status, COUNT(*) AS count
        FROM orders WHERE created_at>=? AND created_at<? GROUP BY status
    ''', (start, end)).fetchall()
    for row in grouped:
        counts[row['status']] = row['count']

    completed_value = db.execute('''
        SELECT COALESCE(SUM(i.quantity*i.unit_price_vnd), 0)
        FROM orders o JOIN order_items i ON i.order_id=o.id
        WHERE o.created_at>=? AND o.created_at<? AND o.status='completed'
    ''', (start, end)).fetchone()[0]
    recent = order_summary_rows(db, ' WHERE o.created_at>=? AND o.created_at<?',
                                (start, end), limit=5)
    return {
        'period': period,
        'period_start_utc': start,
        'period_end_utc': end,
        'generated_at_utc': utc_iso_timestamp(datetime.now(timezone.utc)),
        'counts': {'orders': sum(counts.values()), **counts},
        'completed_value_vnd': completed_value,
        'needs_confirmation': all_orders_count(db, 'pending'),
        'shipping_orders': all_orders_count(db, 'shipping'),
        'latest_orders': recent,
    }


def admin_user(db, raw_token):
    if not raw_token:
        return None
    return db.execute('''
        SELECT u.id, u.name, u.email
        FROM admin_sessions s JOIN users u ON u.id=s.user_id
        WHERE s.token_hash=? AND s.expires_at>? AND s.session_kind='android'
          AND u.role='admin'
    ''', (token_hash(raw_token), int(time.time()))).fetchone()


def login(db, body):
    email = string(body, 'email', 254).lower()
    supplied_password = password(body)
    user = db.execute('SELECT id, name, email, role, password_hash FROM users WHERE email=?',
                      (email,)).fetchone()
    if user is None:
        hash_password(supplied_password)
    if user is None or not check_password(supplied_password, user['password_hash']) or user['role'] != 'admin':
        raise ApiError(401, 'Email hoặc mật khẩu quản trị không đúng.')

    raw_token = secrets.token_urlsafe(32)
    now = int(time.time())
    expires_at = now + SESSION_SECONDS
    inserted = db.execute('''
        INSERT INTO admin_sessions(token_hash,user_id,expires_at,session_kind)
        SELECT ?,id,?,'android' FROM users
        WHERE id=? AND role='admin' AND password_hash=?
    ''', (token_hash(raw_token), expires_at, user['id'], user['password_hash'])).rowcount
    if not inserted:
        raise ApiError(401, 'Tài khoản quản trị vừa được thay đổi. Hãy đăng nhập lại.')
    return {'token': raw_token, 'expires_at': expires_at,
            'user': {'id': user['id'], 'name': user['name'], 'email': user['email']}}, 200


def order_list(db, request_path):
    params = {key: values[-1] for key, values in parse_qs(
        urlsplit(request_path).query, keep_blank_values=True).items()}
    status = params.get('status', '')
    query = params.get('q', '').strip().removeprefix('#')
    page_text = params.get('page', '1')
    if status and status not in STATUS_LABELS:
        raise ApiError(400, 'Bộ lọc trạng thái không hợp lệ.')
    if not re.fullmatch(r'[0-9]{1,19}', page_text):
        raise ApiError(400, 'Trang không hợp lệ.')
    page = max(1, min(int(page_text), 2**31 - 1))
    if query and (not re.fullmatch(r'[0-9]{1,19}', query) or not 0 < int(query) <= MAX_SQLITE_ID):
        raise ApiError(400, 'Nhập mã đơn bằng chữ số.')

    filters = []
    args = []
    if status:
        filters.append('o.status=?')
        args.append(status)
    if query:
        filters.append('o.id=?')
        args.append(int(query))
    period_start = params.get('from_utc', '')
    period_end = params.get('to_utc', '')
    if bool(period_start) != bool(period_end):
        raise ApiError(400, 'Cần truyền đủ mốc thời gian lọc.')
    if period_start:
        timestamp_pattern = r'[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}'
        if not re.fullmatch(timestamp_pattern, period_start) or not re.fullmatch(timestamp_pattern, period_end):
            raise ApiError(400, 'Mốc thời gian không hợp lệ.')
        if period_start >= period_end:
            raise ApiError(400, 'Mốc bắt đầu phải trước mốc kết thúc.')
        filters.extend(('o.created_at>=?', 'o.created_at<?'))
        args.extend((period_start, period_end))

    where = ' WHERE ' + ' AND '.join(filters) if filters else ''
    total = db.execute('SELECT COUNT(*) FROM orders o' + where, args).fetchone()[0]
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(page, pages)
    items = order_summary_rows(db, where, args, PAGE_SIZE, (page - 1) * PAGE_SIZE)
    return {'items': items, 'page': page, 'page_size': PAGE_SIZE,
            'total': total, 'pages': pages}


def order_detail_with_history(db, order_id):
    order = order_detail(db, order_id)
    order['status_history'] = [dict(row) for row in db.execute('''
        SELECT h.status, h.created_at, u.name AS actor
        FROM order_status_history h LEFT JOIN users u ON u.id=h.actor_user_id
        WHERE h.order_id=? ORDER BY h.id
    ''', (order_id,)).fetchall()]
    order['allowed_transitions'] = list(ORDER_TRANSITIONS.get(order['status'], ()))
    return order


def dispatch_admin(method, path, body, raw_token, db_path):
    route = urlsplit(path).path
    if route == API_PREFIX + '/auth/login' and method == 'POST':
        try:
            with connection(db_path) as db:
                db.execute('BEGIN IMMEDIATE')
                db.execute('DELETE FROM admin_sessions WHERE expires_at<=?', (int(time.time()),))
                return login(db, body)
        except ApiError as exc:
            return {'message': exc.message}, exc.status

    try:
        with connection(db_path) as db:
            operator = admin_user(db, raw_token)
            if operator is None:
                raise ApiError(401, 'Phiên quản trị không hợp lệ hoặc đã hết hạn.')

            if route == API_PREFIX + '/auth/session' and method == 'GET':
                return {'user': {'id': operator['id'], 'name': operator['name'],
                                 'email': operator['email']}}, 200
            if route == API_PREFIX + '/auth/logout' and method == 'POST':
                db.execute("DELETE FROM admin_sessions WHERE token_hash=? AND session_kind='android'",
                           (token_hash(raw_token),))
                return {'message': 'Đã đăng xuất'}, 200
            if route == API_PREFIX + '/dashboard' and method == 'GET':
                db.execute('BEGIN')
                params = {key: values[-1] for key, values in parse_qs(
                    urlsplit(path).query, keep_blank_values=True).items()}
                return dashboard(db, params.get('period', 'today')), 200

            if route.startswith(API_PREFIX + '/orders') and method == 'GET':
                db.execute('BEGIN')
                suffix = route[len(API_PREFIX + '/orders'):]
                if suffix.startswith('/'):
                    match = re.fullmatch(r'/([0-9]{1,19})', suffix)
                    if not match or not 0 < int(match[1]) <= MAX_SQLITE_ID:
                        raise ApiError(404, 'Không tìm thấy đơn hàng.')
                    return order_detail_with_history(db, int(match[1])), 200
                return order_list(db, path), 200

            match = re.fullmatch(re.escape(API_PREFIX) + r'/orders/([0-9]{1,19})/status', route)
            if match and method == 'PUT':
                order_id = int(match[1])
                target = string(body, 'status', 20)
                expected = string(body, 'expected_status', 20)
                if not 0 < order_id <= MAX_SQLITE_ID or target not in STATUS_LABELS or expected not in STATUS_LABELS:
                    raise ApiError(400, 'Trạng thái đơn hàng không hợp lệ.')
                change_order_status(db, order_id, target, operator['id'], expected_status=expected)
                return order_detail_with_history(db, order_id), 200

            raise ApiError(404, 'Không tìm thấy API quản trị.')
    except ApiError as exc:
        return {'message': exc.message}, exc.status
    except sqlite3.IntegrityError:
        return {'message': 'Dữ liệu trùng hoặc không hợp lệ'}, 409
