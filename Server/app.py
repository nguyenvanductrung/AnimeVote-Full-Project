import os
from pathlib import Path
from datetime import timedelta

import click
from flask import Flask, current_app, jsonify, request

from admin import admin
from database import DB, init_db
from service import dispatch
from demo_seed import seed_demo_database


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=DB,
        MAX_CONTENT_LENGTH=512 * 1024,
        SECRET_KEY=os.environ.get('ANIMEVOTE_ADMIN_SESSION_SECRET'),
        SESSION_COOKIE_NAME='animevote_admin',
        SESSION_COOKIE_PATH='/admin',
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=os.environ.get('ANIMEVOTE_ADMIN_INSECURE_HTTP') != '1',
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_REFRESH_EACH_REQUEST=False,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )
    if config:
        app.config.update(config)
    app.json.ensure_ascii = False
    init_db(app.config['DATABASE'])
    app.register_blueprint(admin, url_prefix='/admin')

    @app.cli.group('demo')
    def demo_commands():
        """Create isolated sample data for local demonstrations."""

    @demo_commands.command('seed')
    @click.option('--database', required=True, type=click.Path(path_type=Path),
                  help='SQLite file reserved for demo data.')
    @click.option('--admin-email', default='admin.demo@example.test', show_default=True)
    def seed_demo(database, admin_email):
        """Seed 40 sample orders and an admin in the specified database."""
        if database.resolve() != Path(current_app.config['DATABASE']).resolve():
            raise click.ClickException(
                'Để tránh ghi nhầm database, --database phải trùng ANIMEVOTE_DB. '
                'Hãy đặt ANIMEVOTE_DB tới file demo riêng rồi chạy lại.'
            )
        seed_demo_database(database, admin_email)

    @app.route('/api/<path:route>', methods=['GET', 'POST', 'PUT'])
    def api(route):
        auth = request.headers.get('Authorization', '')
        token = auth[7:] if auth.startswith('Bearer ') else ''
        api_path = '/api/' + route
        if route.startswith('admin/v1/') and request.query_string:
            api_path += '?' + request.query_string.decode('ascii')
        result, status = dispatch(
            request.method, api_path, request.get_json(silent=True), token,
            db_path=app.config['DATABASE'],
            idempotency_key=request.headers.get('Idempotency-Key', ''),
            admin_key=request.headers.get('X-Admin-Key', ''),
        )
        response = jsonify(result)
        if api_path.startswith('/api/admin/v1/'):
            response.headers['Cache-Control'] = 'no-store'
        return response, status

    @app.errorhandler(404)
    def missing(_):
        return jsonify(message='Không tìm thấy API'), 404

    @app.errorhandler(413)
    def large(_):
        return jsonify(message='Dữ liệu quá lớn'), 413

    @app.errorhandler(500)
    def error(_):
        return jsonify(message='Lỗi máy chủ'), 500

    return app
