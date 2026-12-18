"""Business logic shared by Flask and isolated integration tests."""
import hashlib, hmac, secrets, time, re, json, base64, binascii
from database import DB, connection
class ApiError(Exception):
    def __init__(self,status,message): self.status=status; self.message=message

def require(ok,message='Dữ liệu không hợp lệ',status=400):
    if not ok: raise ApiError(status,message)
def string(b,key,limit=200,optional=False):
    v=b.get(key,'')
    require(isinstance(v,str) and len(v)<=limit and (optional or bool(v.strip())),f'{key} không hợp lệ')
    return v.strip()
def password(b,key='password'):
    v=b.get(key); require(isinstance(v,str) and 8<=len(v)<=128,'Mật khẩu từ 8 đến 128 ký tự'); return v
def hash_password(p):
    salt=secrets.token_bytes(16); return salt.hex()+':'+hashlib.pbkdf2_hmac('sha256',p.encode(),salt,600000).hex()
def check_password(p,stored):
    salt,digest=stored.split(':'); return hmac.compare_digest(hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),600000).hex(),digest)
def token_hash(t): return hashlib.sha256(t.encode()).hexdigest()
def public_user(db,uid):
    return dict(db.execute('SELECT id,name,email,phone,avatar FROM users WHERE id=?',(uid,)).fetchone())
def rows(db,sql,args=()): return [dict(r) for r in db.execute(sql,args)]
def integer(b,key,lo=1,hi=2147483647):
    v=b.get(key); require(type(v) is int and lo<=v<=hi,f'{key} không hợp lệ'); return v
ORDER_SQL='SELECT o.id,o.product_id,p.name AS product_name,o.quantity,o.unit_price_vnd,o.quantity*o.unit_price_vnd AS total_price_vnd,o.status,o.created_at FROM orders o JOIN products p ON p.id=o.product_id'

def dispatch(method,path,body=None,token='',db_path=DB):
    """Returns (JSON value, status code). Mutations are committed before return."""
    try:
        if method in ('POST','PUT'): require(isinstance(body,dict),'Body phải là JSON object')
        b=body or {}; key=(method,path)
        with connection(db_path) as db:
            if key==('GET','/api/health'): return {'status':'ok'},200
            if key==('POST','/api/auth/register'):
                name=string(b,'name',100); email=string(b,'email',254).lower(); pw=password(b)
                require(bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email)),'Email không hợp lệ')
                require(not db.execute('SELECT 1 FROM users WHERE email=?',(email,)).fetchone(),'Email đã tồn tại',409)
                uid=db.execute('INSERT INTO users(name,email,password_hash) VALUES(?,?,?)',(name,email,hash_password(pw))).lastrowid
                return {'id':uid},201
            if key==('POST','/api/auth/login'):
                email=string(b,'email',254).lower(); pw=password(b)
                u=db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
                require(u is not None and check_password(pw,u['password_hash']),'Email hoặc mật khẩu không đúng',401)
                t=secrets.token_urlsafe(32); db.execute('DELETE FROM sessions WHERE expires_at<=?',(int(time.time()),)); db.execute('INSERT INTO sessions VALUES(?,?,?)',(token_hash(t),u['id'],int(time.time())+86400*7))
                return {'token':t,'user':public_user(db,u['id'])},200
            uid=None
            if token:
                s=db.execute('SELECT user_id FROM sessions WHERE token_hash=? AND expires_at>?',(token_hash(token),int(time.time()))).fetchone()
                if s: uid=s['user_id']
            if key==('GET','/api/anime'): return rows(db,'SELECT * FROM anime ORDER BY id'),200
            if key==('GET','/api/products'): return rows(db,'SELECT * FROM products ORDER BY sort_order,id'),200
            if key==('GET','/api/votes/results'):
                return rows(db,'SELECT a.id AS anime_id,a.title,COUNT(v.id) AS vote_count FROM anime a LEFT JOIN votes v ON a.id=v.anime_id GROUP BY a.id ORDER BY vote_count DESC,a.id'),200
            protected={('POST','/api/auth/logout'),('POST','/api/auth/password'),('GET','/api/profile'),('PUT','/api/profile'),('GET','/api/address'),('PUT','/api/address'),('POST','/api/votes'),('GET','/api/votes/history'),('POST','/api/orders'),('GET','/api/orders'),('GET','/api/orders/latest')}
            require(key in protected,'Không tìm thấy API',404); require(uid is not None,'Hãy đăng nhập lại',401)
            if key==('POST','/api/auth/logout'):
                db.execute('DELETE FROM sessions WHERE token_hash=?',(token_hash(token),)); return {'message':'Đã đăng xuất'},200
            if key==('POST','/api/auth/password'):
                old=password(b,'current_password'); new=password(b,'new_password'); u=db.execute('SELECT password_hash FROM users WHERE id=?',(uid,)).fetchone()
                require(check_password(old,u[0]),'Mật khẩu hiện tại không đúng',403); db.execute('UPDATE users SET password_hash=? WHERE id=?',(hash_password(new),uid)); db.execute('DELETE FROM sessions WHERE user_id=? AND token_hash<>?',(uid,token_hash(token))); return {'message':'Đã đổi mật khẩu'},200
            if key==('GET','/api/profile'): return public_user(db,uid),200
            if key==('PUT','/api/profile'):
                u=public_user(db,uid); name=string(b,'name',100); phone=string(b,'phone',30,True); avatar=b.get('avatar',u['avatar']); require(isinstance(avatar,str) and len(avatar)<=400000,'Ảnh quá lớn');
                if avatar:
                    try: raw=base64.b64decode(avatar,validate=True)
                    except (ValueError,binascii.Error): raise ApiError(400,'Ảnh không hợp lệ')
                    require(raw.startswith(b'\xff\xd8\xff'),'Chỉ nhận ảnh JPEG')
                db.execute('UPDATE users SET name=?,phone=?,avatar=? WHERE id=?',(name,phone,avatar,uid)); return public_user(db,uid),200
            if key==('GET','/api/address'):
                a=db.execute('SELECT * FROM addresses WHERE user_id=?',(uid,)).fetchone(); return {'address':dict(a) if a else None},200
            if key==('PUT','/api/address'):
                fields=['recipient','phone','province','district','ward','detail']; vals=[string(b,k,300) for k in fields]; default=b.get('is_default',True); require(type(default) is bool,'is_default không hợp lệ'); db.execute('INSERT INTO addresses VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET recipient=excluded.recipient,phone=excluded.phone,province=excluded.province,district=excluded.district,ward=excluded.ward,detail=excluded.detail,is_default=excluded.is_default',(uid,*vals,int(default))); return {'message':'Đã lưu địa chỉ'},200
            if key==('POST','/api/votes'):
                aid=integer(b,'anime_id'); require(db.execute('SELECT 1 FROM anime WHERE id=?',(aid,)).fetchone(),'Không tìm thấy phim',404); vid=db.execute('INSERT INTO votes(user_id,anime_id) VALUES(?,?)',(uid,aid)).lastrowid; return {'id':vid,'anime_id':aid},201
            if key==('GET','/api/votes/history'): return rows(db,'SELECT v.id,v.anime_id,a.title,v.created_at FROM votes v JOIN anime a ON a.id=v.anime_id WHERE v.user_id=? ORDER BY v.id DESC',(uid,)),200
            if key==('POST','/api/orders'):
                pid=integer(b,'product_id'); q=integer(b,'quantity',1,99); p=db.execute('SELECT price_vnd FROM products WHERE id=?',(pid,)).fetchone(); require(p is not None,'Không tìm thấy sản phẩm',404)
                a=db.execute('SELECT * FROM addresses WHERE user_id=?',(uid,)).fetchone(); snapshot=json.dumps(dict(a),ensure_ascii=False) if a else ''
                oid=db.execute('INSERT INTO orders(user_id,product_id,quantity,unit_price_vnd,address_snapshot) VALUES(?,?,?,?,?)',(uid,pid,q,p[0],snapshot)).lastrowid; return dict(db.execute(ORDER_SQL+' WHERE o.id=?',(oid,)).fetchone()),201
            if key==('GET','/api/orders'): return rows(db,ORDER_SQL+' WHERE o.user_id=? ORDER BY o.id DESC',(uid,)),200
            if key==('GET','/api/orders/latest'):
                r=db.execute(ORDER_SQL+' WHERE o.user_id=? ORDER BY o.id DESC LIMIT 1',(uid,)).fetchone(); return {'order':dict(r) if r else None},200
    except ApiError as e: return {'message':e.message},e.status
    except __import__('sqlite3').IntegrityError: return {'message':'Dữ liệu trùng hoặc không hợp lệ'},409
