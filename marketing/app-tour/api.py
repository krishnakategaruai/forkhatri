import json, subprocess, urllib.request, uuid
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
_c = {}
def cookie(p):
    if p not in _c:
        _c[p] = subprocess.run([str(ROOT / "platform/identity-service/.venv/Scripts/python"), str(ROOT / "platform/identity-service/scripts/dev_session.py"), p, "--cookie-header"], capture_output=True, text=True, check=True).stdout.strip().removeprefix("Cookie: ")
    return _c[p]
def call(port, who, method, path, body=None, quiet=False):
    web = {8011: 3011, 8014: 3014}[port]
    req = urllib.request.Request(f"http://localhost:{port}{path}", method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={"Cookie": cookie(who), "Content-Type": "application/json", "Origin": f"http://localhost:{web}", "Idempotency-Key": str(uuid.uuid4())})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read(); return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        if not quiet: print(f"  FAIL {who} {method} {path}: {e.code} {e.read().decode()[:260]}")
        return None
