"""Exercise the demo on a connected emulator using synthetic credentials.

Run with --run to create a test account, vote and demo order on the configured
backend. --sign-out-existing additionally permits logging out the current app
session. Screenshots contain only the synthetic test account after registration.
"""
import argparse
import subprocess
import time
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--adb", required=True)
parser.add_argument("--run", action="store_true")
parser.add_argument("--sign-out-existing", action="store_true")
parser.add_argument("--resume-vote", action="store_true")
parser.add_argument("--leave-signed-in", action="store_true")
parser.add_argument("--search-only", action="store_true")
parser.add_argument("--test-vote", action="store_true")
args = parser.parse_args()
if not args.run:
    parser.error("Pass --run to create synthetic demo data.")
out = Path(__file__).resolve().parents[1] / "evidence" / "ui"
out.mkdir(parents=True, exist_ok=True)


def adb(*parts):
    return subprocess.check_output([args.adb, *parts], stderr=subprocess.DEVNULL)


def nodes():
    adb("shell", "uiautomator", "dump", "/sdcard/av-window.xml")
    return ET.fromstring(adb("exec-out", "cat", "/sdcard/av-window.xml")).iter("node")


def locate(resource=None, text=None, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for node in nodes():
            if resource and node.get("resource-id") != "com.example.animevote:id/" + resource:
                continue
            if text and node.get("text") != text:
                continue
            bounds = node.get("bounds", "")
            if bounds and bounds != "[0,0][0,0]":
                return bounds
        time.sleep(0.5)
    raise RuntimeError(f"View not found: {resource or text}")


def tap(resource=None, text=None):
    import re
    for attempt in range(5):
        try:
            bounds = locate(resource, text, timeout=3)
            break
        except RuntimeError:
            if attempt == 4:
                raise
            adb("shell", "input", "swipe", "500", "1700", "500", "650", "450")
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", bounds))
    adb("shell", "input", "tap", str((x1+x2)//2), str((y1+y2)//2))
    time.sleep(0.6)


def enter(resource, value, replace=False):
    tap(resource)
    if replace:
        adb("shell", "input", "keycombination", "113", "29")
    adb("shell", "input", "text", value.replace(" ", "%s"))
    time.sleep(0.5)
    ime = adb("shell", "dumpsys", "input_method").decode(errors="replace")
    if "mInputShown=true" in ime or "mIsInputViewShown=true" in ime:
        adb("shell", "input", "keyevent", "4")
        time.sleep(0.5)


def shot(name, marker):
    locate(marker)
    time.sleep(0.7)
    (out / (name + ".png")).write_bytes(adb("exec-out", "screencap", "-p"))
    print("Captured", name, flush=True)


if args.search_only:
    tap("btnNavShop")
    locate("edtSearchProduct")
    tap("btnFilterSticker")
    enter("edtSearchProduct", "NoMatchingProductXYZ")
    shot("18-empty-search", "tvNoProducts")
    tap("btnNavVote")
    enter("edtSearchAnime", "Naruto")
    tap("spAnime")
    tap(text="Naruto")
    locate("imgVotePoster")
    shot("19-vote-preview", "imgVotePoster")
    if args.test_vote:
        tap("btnVote")
        time.sleep(2)
        shot("20-vote-feedback", "rvVoteResults")
    tap("btnNavHome")
    print("Search and preview PASS")
    raise SystemExit(0)

if not args.resume_vote:
    try:
        locate("btnLogin", timeout=3)
    except RuntimeError:
        if not args.sign_out_existing:
            raise SystemExit("Existing session detected. Use --sign-out-existing to log out.")
        tap("btnNavSettings")
        tap("btnLogout")
        tap("btnConfirmLogout")
    email = "ui" + uuid.uuid4().hex[:12] + "@example.test"
    password = "DemoPass123"
    shot("01-login", "btnLogin")
    tap("tvRegister")
    shot("02-register", "btnRegister")
    enter("edtFullName", "UI Test")
    enter("edtEmail", email)
    enter("edtPassword", password)
    enter("edtConfirmPassword", password)
    tap("btnRegister")
    shot("03-registered", "btnGoLogin")
    tap("btnGoLogin")
    enter("edtEmail", email)
    enter("edtPassword", password)
    tap("btnLogin")
    shot("04-home", "btnGoVote")
    tap("btnNavVote")
    shot("05-vote", "spAnime")
    tap("spAnime")
time.sleep(1)
choices = [n.get("text") for n in nodes() if n.get("text") and n.get("class") == "android.widget.CheckedTextView"]
title = next((x for x in choices if x != "Chọn phim"), None)
if not title:
    raise RuntimeError("No anime in dropdown")
tap(text=title)
tap("btnVote")
time.sleep(1)
shot("06-vote-result", "rvVoteResults")
tap("btnNavShop")
shot("07-shop-empty", "btnBrowseProducts")
tap("btnBrowseProducts")
shot("08-shop", "rvProducts")
tap("btnOrder")
shot("09-order-dialog", "btnConfirmOrder")
tap("btnConfirmOrder")
shot("10-order-success", "btnViewOrders")
tap("btnViewOrders")
shot("11-orders", "rvOrders")
adb("shell", "input", "keyevent", "4")
tap("btnNavSettings")
shot("12-settings", "btnProfile")
tap("btnProfile")
shot("13-profile", "btnSaveProfile")
enter("edtFullName", "UI Verified", replace=True)
enter("edtPhone", "0901234567")
tap("btnSaveProfile")
locate("btnProfile")
tap("btnShippingAddress")
shot("15-address", "btnSaveAddress")
for field, value in [("edtRecipientName", "UI Verified"), ("edtPhone", "0901234567"),
                     ("edtProvince", "Ha Noi"), ("edtDistrict", "Ba Dinh"),
                     ("edtWard", "Phuc Xa"), ("edtAddressDetail", "1 Test Street")]:
    enter(field, value)
tap("btnSaveAddress")
locate("btnProfile")
tap("btnChangePassword")
shot("14-password", "btnChangePassword")
enter("edtCurrentPassword", "DemoPass123")
enter("edtNewPassword", "DemoPass456")
enter("edtConfirmPassword", "DemoPass456")
tap("btnChangePassword")
locate("btnProfile")
tap("btnVoteHistory")
shot("16-history", "rvVoteHistory")
adb("shell", "input", "keyevent", "4")
tap("btnLogout")
shot("17-logout", "btnConfirmLogout")
tap("btnConfirmLogout")
locate("btnLogin")
if args.leave_signed_in and not args.resume_vote:
    enter("edtEmail", email)
    enter("edtPassword", "DemoPass456")
    tap("btnLogin")
    locate("btnGoVote")
print("UI smoke PASS")
