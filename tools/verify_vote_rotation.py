"""Verify search and selection after rotation in the verification APK."""
import argparse
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('--adb',required=True)
parser.add_argument('--run',action='store_true')
args=parser.parse_args()
if not args.run:
    parser.error('--run is required')
package='com.example.animevote.verification'

def adb(*parts):
    return subprocess.check_output([args.adb,*parts],stderr=subprocess.DEVNULL)

def find(resource=None,text=None,timeout=20):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        adb('shell','uiautomator','dump','/sdcard/av-rotation.xml')
        root=ET.fromstring(adb('exec-out','cat','/sdcard/av-rotation.xml'))
        for node in root.iter('node'):
            if resource and node.get('resource-id')!=package+':id/'+resource: continue
            if text and node.get('text')!=text: continue
            bounds=tuple(map(int,re.findall(r'\d+',node.get('bounds',''))))
            if len(bounds)==4 and bounds!=(0,0,0,0): return node,bounds
        time.sleep(.4)
    raise RuntimeError('Missing '+str(resource or text))

def tap(resource=None,text=None):
    _,(x1,y1,x2,y2)=find(resource,text)
    adb('shell','input','tap',str((x1+x2)//2),str((y1+y2)//2))
    time.sleep(.6)

tap('btnNavVote')
tap('edtSearchAnime')
adb('shell','input','text','Naruto')
adb('shell','input','keyevent','4')
tap('spAnime')
tap(text='Naruto')
find('tvVoteSelection',text='Naruto')
accel=adb('shell','settings','get','system','accelerometer_rotation').decode().strip()
rotation=adb('shell','settings','get','system','user_rotation').decode().strip()
try:
    adb('shell','settings','put','system','accelerometer_rotation','0')
    adb('shell','settings','put','system','user_rotation','1')
    time.sleep(3)
    node,_=find('edtSearchAnime')
    assert node.get('text')=='Naruto',node.get('text')
    out=Path(__file__).resolve().parents[1]/'evidence'/'commerce-ui'
    out.mkdir(parents=True,exist_ok=True)
    (out/'07-vote-rotated.png').write_bytes(adb('exec-out','screencap','-p'))
    adb('shell','input','swipe','600','750','600','250','500')
    time.sleep(1)
    find('tvVoteSelection',text='Naruto')
finally:
    adb('shell','settings','put','system','user_rotation',rotation if rotation!='null' else '0')
    adb('shell','settings','put','system','accelerometer_rotation',accel if accel!='null' else '1')
print('Vote rotation PASS')
