import json
import subprocess
import sys
import urllib.request
from pathlib import Path

root = 'http://127.0.0.1:5000'
backend = Path('.').resolve()
proc = None

def req(method, url, data=None, headers=None):
    payload = None if data is None else json.dumps(data).encode()
    r = urllib.request.Request(url, data=payload, method=method, headers=headers or {})
    if payload is not None:
        r.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(r, timeout=3) as resp:
        return resp.read().decode(), resp.status

try:
    req('GET', root)
except Exception:
    proc = subprocess.Popen([sys.executable, 'app.py'], cwd=str(backend))
    for _ in range(60):
        try:
            req('GET', root)
            break
        except Exception:
            pass
    else:
        print('SERVER_NOT_READY')
        if proc:
            proc.kill()
        sys.exit(1)

phone = '8296648667'
try:
    txt, _ = req('POST', root + '/api/send-otp', {'phone': phone})
    send = json.loads(txt)
    print('SEND_KEYS=' + ','.join(send.keys()))
    print('SEND_JSON=' + json.dumps(send, separators=(',', ':')))
except Exception as e:
    print('SEND_ERROR=' + str(e))
    if proc:
        proc.kill()
    sys.exit(1)

otp = send.get('otp_dev')
if not otp:
    print('NO_OTP_DEV')
    if proc:
        proc.kill()
    sys.exit(1)

try:
    txt, _ = req('POST', root + '/api/verify-otp', {'phone': phone, 'otp': otp, 'password': 'worker123', 'role': 'worker'})
    verify = json.loads(txt)
    print('VERIFY_KEYS=' + ','.join(verify.keys()))
    print('VERIFY_JSON=' + json.dumps(verify, separators=(',', ':')))
except Exception as e:
    print('VERIFY_ERROR=' + str(e))
    if proc:
        proc.kill()
    sys.exit(1)

token = verify.get('token')
if not token:
    print('NO_TOKEN')
    if proc:
        proc.kill()
    sys.exit(1)

try:
    txt, _ = req('GET', root + '/api/worker/dashboard', headers={'Authorization': 'Bearer ' + token})
    dash = json.loads(txt)
    print('DASH_KEYS=' + ','.join(dash.keys()))
    for k in ('assignedTasks', 'history', 'notifications'):
        v = dash.get(k)
        c = len(v) if hasattr(v, '__len__') else 0
        print(f'{k}={c}')
except Exception as e:
    print('DASH_ERROR=' + str(e))
    if proc:
        proc.kill()
    sys.exit(1)

if proc:
    proc.kill()
