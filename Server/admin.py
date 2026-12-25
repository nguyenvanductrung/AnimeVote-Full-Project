"""Server-rendered administration pages and operator sessions."""

import re
import secrets
import sqlite3
import time

import click
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for

from commerce import ORDER_TRANSITIONS, change_order_status, order_detail
from database import connection
from service import ApiError, check_password, hash_password, password, string, token_hash

admin = Blueprint('admin', __name__, template_folder='templates',
                  static_folder='admin_static', static_url_path='/assets')

STATUS_LABELS = {
    'pending': 'Chờ xác nhận',
    'confirmed': 'Đã xác nhận',
    'shipping': 'Đang giao',
    'completed': 'Hoàn thành',
    'cancelled': 'Đã hủy',
}
PAGE_SIZE = 20
MAX_SQLITE_ID = 2**63 - 1


def error_page(message, status):
    return render_template('admin/error.html', message=message), status


def csrf_token():
    if 'csrf' not in session:
        session['csrf'] = secrets.token_urlsafe(32)
    return session['csrf']


@admin.context_processor
def template_helpers():
    return {'status_labels': STATUS_LABELS, 'csrf_token': csrf_token}


@admin.before_request
def check_admin_session():
    g.operator = None
    if request.endpoint == 'admin.static':
        return None
    if len(current_app.secret_key or '') < 32:
        return error_page('Chưa cấu hình phiên đăng nhập quản trị trên server.', 503)

    token = session.get('admin_token')
    if token:
        with connection(current_app.config['DATABASE']) as db:
            g.operator = db.execute('''
                SELECT u.id, u.name
                FROM admin_sessions s JOIN users u ON u.id=s.user_id
                WHERE s.token_hash=? AND s.expires_at>? AND u.role='admin'
            ''', (token_hash(token), int(time.time()))).fetchone()
        if g.operator is None:
            session.clear()

    if g.operator is None and request.endpoint != 'admin.login':
        return redirect(url_for('admin.login'), code=303)
    if request.method == 'POST':
        expected = session.get('csrf')
        supplied = request.form.get('csrf_token', '')
        if not expected or not secrets.compare_digest(expected.encode(), supplied.encode()):
            return error_page('Biểu mẫu đã hết hiệu lực. Mở lại trang và thử lại.', 400)
    return None


@admin.after_request
def protect_admin_pages(response):
    if request.endpoint != 'admin.static':
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Content-Security-Policy'] = (
            "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
        )
        response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@admin.route('/login', methods=['GET', 'POST'])
def login():
    if g.operator:
        return redirect(url_for('admin.orders'), code=303)
    if request.method == 'GET':
        return render_template('admin/login.html')

    email = request.form.get('email', '').strip().lower()
    supplied_password = request.form.get('password', '')
    if len(email) <= 254 and 8 <= len(supplied_password) <= 128:
        with connection(current_app.config['DATABASE']) as db:
            user = db.execute('SELECT id, role, password_hash FROM users WHERE email=?', (email,)).fetchone()
            if user is None:
                hash_password(supplied_password)
            elif check_password(supplied_password, user['password_hash']) and user['role'] == 'admin':
                token = secrets.token_urlsafe(32)
                now = int(time.time())
                expires = now + int(current_app.permanent_session_lifetime.total_seconds())
                db.execute('DELETE FROM admin_sessions WHERE expires_at<=?', (now,))
                inserted = db.execute('''
                    INSERT INTO admin_sessions(token_hash,user_id,expires_at)
                    SELECT ?,id,? FROM users WHERE id=? AND role='admin' AND password_hash=?
                ''', (token_hash(token), expires, user['id'], user['password_hash'])).rowcount
                if inserted:
                    session.clear()
                    session.permanent = True
                    session['admin_token'] = token
                    return redirect(url_for('admin.orders'), code=303)

    return render_template('admin/login.html', error='Email hoặc mật khẩu quản trị không đúng.',
                           email=email[:254]), 401


@admin.post('/logout')
def logout():
    with connection(current_app.config['DATABASE']) as db:
        db.execute('DELETE FROM admin_sessions WHERE token_hash=?', (token_hash(session['admin_token']),))
    session.clear()
    return redirect(url_for('admin.login'), code=303)


@admin.get('/orders')
@admin.get('', strict_slashes=False)
def orders():
    status = request.args.get('status', '')
    query = request.args.get('q', '').strip().removeprefix('#')
    page = request.args.get('page', 1, type=int)
    if status and status not in STATUS_LABELS:
        return error_page('Bộ lọc trạng thái không hợp lệ.', 400)
    if query and (not re.fullmatch(r'[0-9]{1,19}', query) or not 0 < int(query) <= MAX_SQLITE_ID):
        return render_template('admin/orders.html', orders=[], query=query[:20], status=status,
                               page=1, pages=1, total=0, error='Nhập mã đơn bằng chữ số.'), 400

    filters = []
    args = []
    if status:
        filters.append('o.status=?')
        args.append(status)
    if query:
        filters.append('o.id=?')
        args.append(int(query))
    where = ' WHERE ' + ' AND '.join(filters) if filters else ''
    with connection(current_app.config['DATABASE']) as db:
        db.execute('BEGIN')
        total = db.execute('SELECT COUNT(*) FROM orders o' + where, args).fetchone()[0]
        pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        page = min(max(page, 1), pages)
        found = db.execute('''
            SELECT o.id, o.status, o.created_at, u.name AS customer,
                   (SELECT SUM(i.quantity*i.unit_price_vnd) FROM order_items i WHERE i.order_id=o.id) AS total
            FROM orders o JOIN users u ON u.id=o.user_id
        ''' + where + ' ORDER BY o.id DESC LIMIT ? OFFSET ?',
                           (*args, PAGE_SIZE, (page - 1) * PAGE_SIZE)).fetchall()
    return render_template('admin/orders.html', orders=found, query=query, status=status,
                           page=page, pages=pages, total=total)


@admin.get('/orders/<int:order_id>')
def show_order(order_id, error=None):
    if not 0 < order_id <= MAX_SQLITE_ID:
        return error_page('Không tìm thấy đơn hàng.', 404)
    try:
        with connection(current_app.config['DATABASE']) as db:
            db.execute('BEGIN')
            order = order_detail(db, order_id)
            history = db.execute('''
                SELECT h.status, h.created_at, h.actor_user_id, u.name AS actor
                FROM order_status_history h LEFT JOIN users u ON u.id=h.actor_user_id
                WHERE h.order_id=? ORDER BY h.id DESC
            ''', (order_id,)).fetchall()
    except ApiError as exc:
        return error_page(exc.message, exc.status)
    return render_template('admin/order.html', order=order, history=history, error=error,
                           transitions=ORDER_TRANSITIONS.get(order['status'], ())), (409 if error else 200)


@admin.post('/orders/<int:order_id>/status')
def update_status(order_id):
    if not 0 < order_id <= MAX_SQLITE_ID:
        return error_page('Không tìm thấy đơn hàng.', 404)
    target = request.form.get('status')
    expected = request.form.get('expected_status')
    if target not in STATUS_LABELS or expected not in STATUS_LABELS:
        return error_page('Trạng thái đơn hàng không hợp lệ.', 400)
    try:
        with connection(current_app.config['DATABASE']) as db:
            change_order_status(db, order_id, target, g.operator['id'], expected_status=expected)
    except ApiError as exc:
        if exc.status == 409:
            return show_order(order_id, error=exc.message)
        return error_page(exc.message, exc.status)
    flash('Đã cập nhật trạng thái đơn hàng.')
    return redirect(url_for('admin.show_order', order_id=order_id), code=303)


@admin.cli.command('create-user')
@click.option('--name', required=True)
@click.option('--email', required=True)
def create_admin_user(name, email):
    """Create a new administrator. Enter the password at the hidden prompt."""
    try:
        name = string({'name': name}, 'name', 100)
        email = string({'email': email}, 'email', 254).lower()
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
            raise click.ClickException('Email không hợp lệ.')
        supplied = click.prompt('Mật khẩu quản trị', hide_input=True, confirmation_prompt=True)
        supplied = password({'password': supplied})
        with connection(current_app.config['DATABASE']) as db:
            db.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,'admin')",
                       (name, email, hash_password(supplied)))
    except ApiError as exc:
        raise click.ClickException(exc.message) from exc
    except sqlite3.IntegrityError as exc:
        raise click.ClickException('Email đã tồn tại. Hãy dùng email riêng cho tài khoản quản trị.') from exc
    click.echo('Đã tạo tài khoản quản trị.')
