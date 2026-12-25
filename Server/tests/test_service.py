import unittest, tempfile, sys, uuid, os, sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from database import init_db, connection
from service import dispatch
class TestService(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.db=Path(self.temp.name)/'test.db'; init_db(self.db)
    def tearDown(self): self.temp.cleanup()
    def call(self,m,p,b=None,t='',status=200,key=None,admin=''):
        if key is None: key=uuid.uuid4().hex
        r,s=dispatch(m,'/api/'+p,b,t,self.db,key,admin); self.assertEqual(s,status,r); return r
    def address(self,t):
        self.call('PUT','address',dict(recipient='Tester',phone='0123456789',province='HN',district='X',ward='Y',detail='Z'),t)
    def signup(self, email='a@example.test'):
        self.call('POST','auth/register',{'name':'Tester','email':email,'password':'Password123'},status=201)
        return self.call('POST','auth/login',{'email':email,'password':'Password123'})['token']
    def test_seed_health_restart(self):
        self.assertEqual(self.call('GET','health')['status'],'ok'); self.assertEqual(len(self.call('GET','products')),65); self.assertEqual(len(self.call('GET','anime')),25); init_db(self.db); self.assertEqual(len(self.call('GET','products')),65)
    def test_register_login_errors(self):
        t=self.signup(); self.call('POST','auth/register',{'name':'X','email':'a@example.test','password':'Password123'},status=409); self.call('POST','auth/login',{'email':'a@example.test','password':'Wrong1234'},status=401); self.call('GET','profile',status=401); self.assertEqual(self.call('GET','profile',t=t)['name'],'Tester')
        with connection(self.db) as db: self.assertNotIn('Password123',db.execute('SELECT password_hash FROM users').fetchone()[0])
    def test_votes_shared_private_history(self):
        t=self.signup(); u=self.signup('b@example.test'); aid=self.call('GET','anime')[0]['id']; self.call('POST','votes',{'anime_id':aid},t,201); self.call('POST','votes',{'anime_id':aid},u,201); self.assertEqual(self.call('GET','votes/results')[0]['vote_count'],2); self.assertEqual(len(self.call('GET','votes/history',t=t)),1); self.call('POST','votes',{'anime_id':True},t,400); self.call('POST','votes',{'anime_id':9999},t,404); init_db(self.db); self.assertEqual(self.call('GET','votes/results')[0]['vote_count'],2)
    def test_orders_price_isolation(self):
        t=self.signup(); u=self.signup('b@example.test'); p=self.call('GET','products')[0]; self.assertIsNone(self.call('GET','orders/latest',t=t)['order'])
        body={'items':[{'product_id':p['id'],'quantity':2,'unit_price_vnd':1}]}
        self.call('POST','orders',body,t,400); self.address(t)
        o=self.call('POST','orders',body,t,201); self.assertEqual(o['total_price_vnd'],2*p['price_vnd']); self.assertEqual(self.call('GET','orders',t=u),[]); self.assertEqual(self.call('GET','orders/latest',t=t)['order']['id'],o['id']); init_db(self.db); self.assertEqual(len(self.call('GET','orders',t=t)),1)
        self.call('GET',f"orders/{o['id']}",t=u,status=404)
        for q in (0,100,True,'2',1.5): self.call('POST','orders',{'items':[{'product_id':p['id'],'quantity':q}]},t,400)
        self.call('POST','orders',{'items':[{'product_id':99999,'quantity':1}]},t,404)
    def test_profile_address(self):
        t=self.signup(); self.call('PUT','profile',{'name':'New','phone':'0123456789'},t); self.assertEqual(self.call('GET','profile',t=t)['name'],'New'); self.assertIsNone(self.call('GET','address',t=t)['address']); a=dict(recipient='New',phone='0123456789',province='HN',district='X',ward='Y',detail='Z',is_default=True); self.call('PUT','address',a,t); self.assertEqual(self.call('GET','address',t=t)['address']['detail'],'Z'); self.call('PUT','address',{},t,400); self.call('PUT','profile',{'name':'X','phone':'','avatar':'bad'},t,400)
    def test_password_logout(self):
        t=self.signup(); t2=self.call('POST','auth/login',{'email':'a@example.test','password':'Password123'})['token']; self.call('POST','auth/password',{'current_password':'Wrong1234','new_password':'NewPass123'},t,403); self.call('POST','auth/password',{'current_password':'Password123','new_password':'NewPass123'},t); self.call('GET','profile',t=t2,status=401); self.call('POST','auth/login',{'email':'a@example.test','password':'Password123'},status=401); self.call('POST','auth/logout',{},t); self.call('GET','profile',t=t,status=401); self.call('POST','auth/login',{'email':'a@example.test','password':'NewPass123'})
    def test_bad_body_unknown(self):
        self.call('POST','auth/register',[],status=400); self.call('GET','no-such',status=404)
    def test_idempotency_cart_and_status(self):
        t=self.signup(); other=self.signup('b@example.test'); self.address(t)
        operator=self.signup('admin@example.test')
        with connection(self.db) as db:
            db.execute("UPDATE users SET role='admin' WHERE email='admin@example.test'")
        products=self.call('GET','products')[:2]
        items=[{'product_id':p['id'],'quantity':2} for p in products]
        for item in items: self.call('PUT','cart',item,t)
        self.assertEqual(len(self.call('GET','cart',t=t)['items']),2)
        self.assertEqual(self.call('GET','cart',t=other)['items'],[])
        key=uuid.uuid4().hex; body={'items':items}
        order=self.call('POST','orders',body,t,201,key)
        self.assertEqual(self.call('POST','orders',body,t,201,key),order)
        self.call('POST','orders',{'items':items[:1]},t,409,key)
        self.call('POST','orders',body,t,400,'')
        self.assertEqual(self.call('GET','cart',t=t)['items'],[])
        self.assertEqual(order['total_price_vnd'],sum(p['price_vnd']*2 for p in products))
        oid=order['id']
        self.call('POST',f'orders/{oid}/cancel',{},other,404)
        self.call('PUT',f'admin/orders/{oid}/status',{'status':'confirmed'},t,403)
        old=os.environ.get('ANIMEVOTE_ADMIN_KEY')
        os.environ['ANIMEVOTE_ADMIN_KEY']='test-admin-secret'
        try:
            self.call('PUT',f'admin/orders/{oid}/status',{'status':'confirmed'},operator,403)
            self.call('PUT',f'admin/orders/{oid}/status',{'status':'confirmed'},t,403,admin='test-admin-secret')
            self.call('PUT',f'admin/orders/{oid}/status',{'status':'completed'},operator,409,admin='test-admin-secret')
            self.call('PUT',f'admin/orders/{oid}/status',{'status':'confirmed'},operator,admin='test-admin-secret')
            self.call('PUT',f'admin/orders/{oid}/status',{'status':'shipping'},operator,admin='test-admin-secret')
            self.call('POST',f'orders/{oid}/cancel',{},t,409)
            result=self.call('PUT',f'admin/orders/{oid}/status',{'status':'completed'},operator,admin='test-admin-secret')
            self.assertEqual([h['status'] for h in result['status_history']],['pending','confirmed','shipping','completed'])
        finally:
            if old is None: os.environ.pop('ANIMEVOTE_ADMIN_KEY',None)
            else: os.environ['ANIMEVOTE_ADMIN_KEY']=old
    def test_vote_replay_and_intentional_repeat(self):
        t=self.signup(); aid=self.call('GET','anime')[0]['id']; key=uuid.uuid4().hex
        body={'anime_id':aid}
        first=self.call('POST','votes',body,t,201,key)
        self.assertEqual(self.call('POST','votes',body,t,201,key),first)
        self.call('POST','votes',{'anime_id':aid+1},t,409,key)
        self.call('POST','votes',body,t,201)
        self.assertEqual(self.call('GET','votes/results')[0]['vote_count'],2)
    def test_concurrent_retries(self):
        t=self.signup(); self.address(t)
        body={'items':[{'product_id':1,'quantity':2},{'product_id':2,'quantity':1}]}
        key=uuid.uuid4().hex
        def send(_): return dispatch('POST','/api/orders',body,t,self.db,key)
        with ThreadPoolExecutor(max_workers=6) as pool:
            responses=list(pool.map(send,range(6)))
        self.assertTrue(all(status==201 for _,status in responses))
        self.assertEqual(len({result['id'] for result,_ in responses}),1)
        self.assertEqual(len(self.call('GET','orders',t=t)),1)
    def test_rank_ties_and_invalid_address(self):
        t=self.signup(); other=self.signup('b@example.test')
        anime=self.call('GET','anime')[:2]
        self.assertTrue(all(r['vote_count']==0 for r in self.call('GET','votes/results')))
        self.call('POST','votes',{'anime_id':anime[0]['id']},t,201)
        self.call('POST','votes',{'anime_id':anime[1]['id']},other,201)
        results=self.call('GET','votes/results')
        self.assertEqual([r['vote_count'] for r in results[:2]],[1,1])
        self.call('POST','votes',{'anime_id':anime[1]['id']},t,201)
        self.assertEqual(self.call('GET','votes/results')[0]['anime_id'],anime[1]['id'])
        self.call('PUT','address',dict(recipient='Test',phone='invalid',province='HN',
                  district='X',ward='Y',detail='Z'),t)
        self.call('POST','orders',{'items':[{'product_id':1,'quantity':1}]},t,400)
        self.assertEqual(self.call('GET','orders',t=t),[])
    def test_legacy_migration(self):
        self.signup()
        with connection(self.db) as db:
            db.execute('DROP TABLE order_items'); db.execute('DROP TABLE order_status_history')
            db.execute('DROP TABLE orders')
            db.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),product_id INTEGER NOT NULL REFERENCES products(id),quantity INTEGER NOT NULL,unit_price_vnd INTEGER NOT NULL,status TEXT NOT NULL CHECK(status IN ('pending','completed')),address_snapshot TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
            db.execute("INSERT INTO orders VALUES(42,1,1,3,123,'completed','legacy address','2025-01-01 00:00:00')")
        init_db(self.db); init_db(self.db)
        with connection(self.db) as db:
            self.assertEqual(tuple(db.execute('SELECT order_id,quantity,unit_price_vnd FROM order_items').fetchone()),(42,3,123))
            self.assertEqual(db.execute('SELECT status FROM order_status_history').fetchone()[0],'completed')
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
if __name__=='__main__': unittest.main()
