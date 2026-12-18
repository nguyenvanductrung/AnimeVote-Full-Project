import unittest, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from database import init_db, connection
from service import dispatch
class TestService(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.db=Path(self.temp.name)/'test.db'; init_db(self.db)
    def tearDown(self): self.temp.cleanup()
    def call(self,m,p,b=None,t='',status=200):
        r,s=dispatch(m,'/api/'+p,b,t,self.db); self.assertEqual(s,status,r); return r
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
        t=self.signup(); u=self.signup('b@example.test'); p=self.call('GET','products')[0]; self.assertIsNone(self.call('GET','orders/latest',t=t)['order']); o=self.call('POST','orders',{'product_id':p['id'],'quantity':2,'unit_price_vnd':1},t,201); self.assertEqual(o['total_price_vnd'],2*p['price_vnd']); self.assertEqual(self.call('GET','orders',t=u),[]); self.assertEqual(self.call('GET','orders/latest',t=t)['order']['id'],o['id']); init_db(self.db); self.assertEqual(len(self.call('GET','orders',t=t)),1)
        for q in (0,100,True,'2',1.5): self.call('POST','orders',{'product_id':p['id'],'quantity':q},t,400)
        self.call('POST','orders',{'product_id':99999,'quantity':1},t,404)
    def test_profile_address(self):
        t=self.signup(); self.call('PUT','profile',{'name':'New','phone':'0123456789'},t); self.assertEqual(self.call('GET','profile',t=t)['name'],'New'); self.assertIsNone(self.call('GET','address',t=t)['address']); a=dict(recipient='New',phone='0123456789',province='HN',district='X',ward='Y',detail='Z',is_default=True); self.call('PUT','address',a,t); self.assertEqual(self.call('GET','address',t=t)['address']['detail'],'Z'); self.call('PUT','address',{},t,400); self.call('PUT','profile',{'name':'X','phone':'','avatar':'bad'},t,400)
    def test_password_logout(self):
        t=self.signup(); t2=self.call('POST','auth/login',{'email':'a@example.test','password':'Password123'})['token']; self.call('POST','auth/password',{'current_password':'Wrong1234','new_password':'NewPass123'},t,403); self.call('POST','auth/password',{'current_password':'Password123','new_password':'NewPass123'},t); self.call('GET','profile',t=t2,status=401); self.call('POST','auth/login',{'email':'a@example.test','password':'Password123'},status=401); self.call('POST','auth/logout',{},t); self.call('GET','profile',t=t,status=401); self.call('POST','auth/login',{'email':'a@example.test','password':'NewPass123'})
    def test_bad_body_unknown(self):
        self.call('POST','auth/register',[],status=400); self.call('GET','no-such',status=404)
if __name__=='__main__': unittest.main()
