"""Pixel verification using the optional verificationInstall debug APK and a test backend.

Creates a synthetic account and order. Requires an already installed verification APK.
"""
import argparse
import re
import subprocess
import time
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--adb', required=True)
parser.add_argument('--run', action='store_true')
parser.add_argument('--resume-address', action='store_true')
parser.add_argument('--resume-home', action='store_true')
parser.add_argument('--resume-shop', action='store_true')
parser.add_argument('--fault', action='store_true', help='Retry a checkout response dropped by fault_server.py')
parser.add_argument('--rotate', action='store_true', help='Verify cart survives rotation')
parser.add_argument('--detail-only', action='store_true', help='Verify an existing test order')
args = parser.parse_args()
if not args.run:
    parser.error('--run is required to create synthetic data')
package = 'com.example.animevote.verification'
out = Path(__file__).resolve().parents[1] / 'evidence' / 'commerce-ui'
out.mkdir(parents=True, exist_ok=True)


def adb(*parts):
    return subprocess.check_output([args.adb, *parts], stderr=subprocess.DEVNULL)


def nodes():
    adb('shell', 'uiautomator', 'dump', '/sdcard/av-verify.xml')
    return list(ET.fromstring(adb('exec-out', 'cat', '/sdcard/av-verify.xml')).iter('node'))


def locate(resource=None, text=None, timeout=20, index=0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        found = []
        for n in nodes():
            if resource and n.get('resource-id') != package + ':id/' + resource:
                continue
            if text and n.get('text', '').casefold() != text.casefold():
                continue
            bounds = n.get('bounds', '')
            if bounds and bounds != '[0,0][0,0]':
                found.append(tuple(map(int, re.findall(r'\d+', bounds))))
        if len(found) > index:
            return found[index]
        time.sleep(.4)
    raise RuntimeError(f'Missing view {resource or text}')


def tap(resource=None, text=None, index=0):
    x1, y1, x2, y2 = locate(resource, text, index=index)
    adb('shell', 'input', 'tap', str((x1+x2)//2), str((y1+y2)//2))
    time.sleep(.5)


def enter(resource, value):
    tap(resource)
    adb('shell', 'input', 'text', value.replace(' ', '%s'))
    time.sleep(.4)
    ime = adb('shell', 'dumpsys', 'input_method').decode(errors='replace')
    if 'mInputShown=true' in ime or 'mIsInputViewShown=true' in ime:
        adb('shell', 'input', 'keyevent', '4')
        time.sleep(.4)


def shot(name, marker):
    locate(marker)
    time.sleep(.5)
    (out / (name + '.png')).write_bytes(adb('exec-out', 'screencap', '-p'))
    print('Captured', name, flush=True)


if args.detail_only:
    tap('btnNavShop')
    tap('btnMyOrders')
    tap('cvOrder')
    shot('04-order-detail','detailTotal')
    print('Order detail PASS',flush=True)
    raise SystemExit(0)

if not args.resume_address and not args.resume_home and not args.resume_shop:
    tap('tvRegister')
    enter('edtFullName', 'Pixel Test')
    email = 'pixel' + uuid.uuid4().hex[:10] + '@example.test'
    enter('edtEmail', email)
    enter('edtPassword', 'DemoPass123')
    enter('edtConfirmPassword', 'DemoPass123')
    tap('btnRegister')
    tap('btnGoLogin')
    enter('edtEmail', email)
    enter('edtPassword', 'DemoPass123')
    tap('btnLogin')
    locate('btnGoVote')
if not args.resume_address:
    if args.resume_shop:
        tap(text='Thử lại')
    else:
        tap('btnNavShop')
    locate('rvProducts')
    tap('btnOrder')
    tap('btnOrder', index=1)
    tap('btnCart')
    shot('01-cart', 'cartTotal')
    if args.rotate:
        accel=adb('shell','settings','get','system','accelerometer_rotation').decode().strip()
        rotation=adb('shell','settings','get','system','user_rotation').decode().strip()
        try:
            adb('shell','settings','put','system','accelerometer_rotation','0')
            adb('shell','settings','put','system','user_rotation','1')
            locate('cartTotal')
            time.sleep(2)
            locate('cartTotal')
            (out / '05-cart-rotated.png').write_bytes(adb('exec-out','screencap','-p'))
        finally:
            adb('shell','settings','put','system','user_rotation',rotation if rotation!='null' else '0')
            adb('shell','settings','put','system','accelerometer_rotation',accel if accel!='null' else '1')
            time.sleep(2)
    tap('btnCheckout')
tap(text='Nhập địa chỉ')
locate('btnSaveAddress')
for field, value in [('edtRecipientName','Pixel Test'), ('edtPhone','0901234567'),
                     ('edtProvince','Ha Noi'), ('edtDistrict','Ba Dinh'),
                     ('edtWard','Phuc Xa'), ('edtAddressDetail','1 Test Street')]:
    enter(field, value)
tap('btnSaveAddress')
locate('btnCheckout')
shot('02-cart-address', 'btnCheckout')
tap('btnCheckout')
locate(text='Kiểm tra đơn hàng')
tap(text='Đặt hàng')
if args.fault:
    locate(text='Thử lại')
    (out / '06-checkout-retry.png').write_bytes(adb('exec-out','screencap','-p'))
    tap(text='Thử lại')
shot('03-success', 'btnViewOrders')
tap('btnViewOrders')
locate('rvOrders')
time.sleep(1)
tap('cvOrder')
locate('detailTotal')
(out / '04-order-detail.png').write_bytes(adb('exec-out', 'screencap', '-p'))
print('Pixel commerce UI PASS', flush=True)
