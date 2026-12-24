"""A member's own photo, against a running Vyapar API: add, change, remove, what
is refused, who can see it, and that a stock picture is never shown as one.
Uses the sample member m_anita and puts her profile back at the end.
    python scripts/check_photo.py [--api http://127.0.0.1:8011]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

fails = 0


def check(ok: bool, label: str) -> None:
    global fails
    fails += not ok
    print(("ok   " if ok else "FAIL ") + label)


def call(api: str, method: str, path: str, member: str | None = "m_anita", data: bytes | None = None, ctype: str | None = None):
    headers = {**({"X-Dev-Member-Id": member} if member else {}), **({"Content-Type": ctype} if ctype else {})}
    try:
        with urllib.request.urlopen(urllib.request.Request(api + path, data=data, method=method, headers=headers)) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default=os.environ.get("VYAPAR_CHECK_API", "http://127.0.0.1:8011"))
    api = ap.parse_args().api

    def send(data: bytes, name: str = "me.jpg", member: str | None = "m_anita"):
        body = b'--b\r\nContent-Disposition: form-data; name="file"; filename="' + name.encode() + b'"\r\nContent-Type: image/jpeg\r\n\r\n' + data + b"\r\n--b--\r\n"
        return call(api, "POST", "/v1/me/profile/photo", member, body, "multipart/form-data; boundary=b")

    def mine():
        return json.loads(call(api, "GET", "/v1/me/profile")[1])["profile"]

    jpeg, webp = b"\xff\xd8\xff" + b"a" * 500, b"RIFF0000WEBP" + b"b" * 500
    before = mine()
    check(before["photo_url"] is None, "no photo to begin with (a stock picture is not a member's photo)")
    status, body, _ = send(jpeg)
    first = json.loads(body).get("photo_url", "")
    check(status == 201 and first.startswith("/v1/photos/"), "a photo is added")
    check(mine()["photo_url"] == first, "it is on the member's profile")
    status, body, headers = call(api, "GET", first, member=None)
    check(status == 200 and body == jpeg and headers["Content-Type"] == "image/jpeg" and headers["X-Content-Type-Options"] == "nosniff", "it opens without a sign-in, as a picture")
    seen = json.loads(call(api, "GET", f"/v1/listings/{before['id']}", "m_ravi")[1])
    check(seen.get("photo_url") == first, "another member sees it on the profile")
    second = json.loads(send(webp)[1])["photo_url"]
    check(second != first and call(api, "GET", first, None)[0] == 404 and call(api, "GET", second, None)[0] == 200, "changing it ends the old address")
    check(send(b"%PDF-1.7" + b"x" * 500, "me.jpg")[0] == 422, "a PDF named .jpg is refused")
    check(send(b"<svg onload=alert(1)>" + b" " * 500, "me.png")[0] == 422, "an SVG is refused")
    check(send(b"\xff\xd8\xff" + b"a" * (400 * 1024))[0] == 413, "over 400 KB is refused")
    check(mine()["photo_url"] == second, "a refused file leaves the photo as it was")
    check(call(api, "DELETE", "/v1/me/profile/photo")[0] == 204 and mine()["photo_url"] is None and call(api, "GET", second, None)[0] == 404, "removing it removes it everywhere")
    check(call(api, "GET", "/v1/photos/not-an-id", None)[0] == 422, "a bad address is refused")
    print("failed:", fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
