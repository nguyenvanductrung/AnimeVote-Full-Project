from flask import Flask, request, jsonify
from database import init_db
from service import dispatch
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=512*1024
app.json.ensure_ascii=False
init_db()
@app.route('/api/<path:route>',methods=['GET','POST','PUT'])
def api(route):
    auth=request.headers.get('Authorization','')
    token=auth[7:] if auth.startswith('Bearer ') else ''
    result,status=dispatch(request.method,'/api/'+route,request.get_json(silent=True),token,
                           idempotency_key=request.headers.get('Idempotency-Key',''),
                           admin_key=request.headers.get('X-Admin-Key',''))
    return jsonify(result),status
@app.errorhandler(404)
def missing(_): return jsonify(message='Không tìm thấy API'),404
@app.errorhandler(413)
def large(_): return jsonify(message='Dữ liệu quá lớn'),413
@app.errorhandler(500)
def error(_): return jsonify(message='Lỗi máy chủ'),500
