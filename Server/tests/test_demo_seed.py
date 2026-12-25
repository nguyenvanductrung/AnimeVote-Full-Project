import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from database import connection, init_db
from service import check_password


class TestDemoSeed(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.app_db = Path(self.work.name) / 'app.sqlite3'
        self.demo_db = Path(self.work.name) / 'demo.sqlite3'
        self.app = create_app({'DATABASE': self.app_db, 'TESTING': True,
                               'SECRET_KEY': 'demo-seed-test-' * 3})

    def run_seed(self, first=False):
        args = ['demo', 'seed', '--database', str(self.demo_db)]
        demo_app = create_app({'DATABASE': self.demo_db, 'TESTING': True,
                               'SECRET_KEY': 'demo-seed-test-' * 3})
        result = demo_app.test_cli_runner().invoke(
            args=args,
            input='DemoAdmin123\nDemoAdmin123\n' if first else None,
        )
        self.assertEqual(result.exit_code, 0, result.output)
        return result

    def test_seed_isolated_repeatable_and_contains_all_statuses(self):
        first = self.run_seed(first=True)
        self.assertIn('40 orders', first.output)
        with connection(self.demo_db) as db:
            admin = db.execute("SELECT role,password_hash FROM users WHERE email='admin.demo@example.test'").fetchone()
            self.assertEqual(admin['role'], 'admin')
            self.assertTrue(check_password('DemoAdmin123', admin['password_hash']))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM users WHERE email LIKE 'demo.customer%@example.test'").fetchone()[0], 8)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM orders').fetchone()[0], 40)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM demo_seed_orders').fetchone()[0], 40)
            self.assertEqual(db.execute('SELECT COUNT(DISTINCT status) FROM orders').fetchone()[0], 5)
            self.assertGreater(db.execute('SELECT COUNT(*) FROM order_items').fetchone()[0], 40)
            self.assertGreater(db.execute('SELECT COUNT(*) FROM order_status_history').fetchone()[0], 40)
            initial_ids = [row[0] for row in db.execute('SELECT order_id FROM demo_seed_orders ORDER BY ordinal')]

        self.run_seed()
        with connection(self.demo_db) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM orders').fetchone()[0], 40)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM demo_seed_orders').fetchone()[0], 40)
            repeated_ids = [row[0] for row in db.execute('SELECT order_id FROM demo_seed_orders ORDER BY ordinal')]
        self.assertEqual(initial_ids, repeated_ids)
        with connection(self.app_db) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM orders').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM users').fetchone()[0], 0)

    def test_seed_does_not_promote_existing_customer(self):
        init_db(self.demo_db)
        with connection(self.demo_db) as db:
            db.execute("INSERT INTO users(name,email,password_hash) VALUES('Customer','admin.demo@example.test','x')")
        demo_app = create_app({'DATABASE': self.demo_db, 'TESTING': True,
                               'SECRET_KEY': 'demo-seed-test-' * 3})
        result = demo_app.test_cli_runner().invoke(
            args=['demo', 'seed', '--database', str(self.demo_db)],
        )
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn('không có quyền admin', result.output)
        with connection(self.demo_db) as db:
            self.assertEqual(db.execute('SELECT role FROM users WHERE email=?',
                                        ('admin.demo@example.test',)).fetchone()[0], 'customer')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM orders').fetchone()[0], 0)

    def test_seed_refuses_database_that_differs_from_app_database(self):
        result = self.app.test_cli_runner().invoke(
            args=['demo', 'seed', '--database', str(self.demo_db)],
        )
        self.assertNotEqual(result.exit_code, 0)
        self.assertFalse(self.demo_db.exists())


if __name__ == '__main__':
    unittest.main()
