"""Run a loopback test backend that drops the first committed order response.

Set ANIMEVOTE_DB to a disposable test database before starting.
"""
import os
import socket
import sys
import threading
from pathlib import Path
from werkzeug.serving import run_simple

if not os.environ.get('ANIMEVOTE_DB'):
    raise SystemExit('ANIMEVOTE_DB must point to a disposable test database')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Server'))
from app import create_app

app = create_app()
lock=threading.Lock()
dropped=False

def fault_app(environ,start_response):
    global dropped
    captured=[]
    def capture(status,headers,exc_info=None):
        captured.append((status,headers,exc_info))
    result=app(environ,capture)
    with lock:
        drop=(not dropped and environ['REQUEST_METHOD']=='POST'
              and environ['PATH_INFO']=='/api/orders' and captured[0][0].startswith('201'))
        if drop: dropped=True
    if drop:
        result.close()
        print('Dropped committed checkout response',flush=True)
        environ['werkzeug.socket'].shutdown(socket.SHUT_RDWR)
        start_response('503 Service Unavailable',[])
        return []
    start_response(*captured[0])
    return result

if __name__=='__main__':
    run_simple('127.0.0.1',5001,fault_app,threaded=True)
