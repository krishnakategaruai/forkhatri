"""python -m pytest deploy/vercel  (no database needed)"""

import asyncio
import json
import re
from types import SimpleNamespace

import pytest

from deploy.vercel import common, latency

SITE = "https://forkhatri.example"


@pytest.fixture(autouse=True)
def site(monkeypatch):
    monkeypatch.setenv("FK_PUBLIC_ORIGIN", SITE)


class Quiet:
    async def __aenter__(self):
        return None

    async def __aexit__(self, *_):
        return None


async def answer(scope, receive, send):
    if scope["path"] == "/broken":
        raise RuntimeError("broken")
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


answer.router = SimpleNamespace(lifespan_context=lambda _app: Quiet())


def call(method, path, **headers):
    sent = []

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": method, "path": path, "headers": [(k.replace("_", "-").encode(), v.encode()) for k, v in headers.items()]}
    app = common.HostedApp(answer, "/api/milavn", None, "key")
    asyncio.run(app(scope, None, send))
    return sent[0]


COOKIE = "__Host-fk_session=x"


@pytest.mark.parametrize(("status", "method", "headers"), [
    (200, "POST", {"cookie": COOKIE, "origin": SITE, "sec_fetch_site": "same-origin"}),
    (403, "POST", {"cookie": COOKIE, "origin": "https://bad.example", "sec_fetch_site": "cross-site"}),
    (403, "DELETE", {"cookie": COOKIE, "origin": "https://bad.example", "host": "forkhatri.example"}),  # an old browser
    (403, "POST", {"cookie": COOKIE, "origin": "null", "sec_fetch_site": "cross-site"}),
    (200, "GET", {"cookie": COOKIE, "sec_fetch_site": "cross-site"}),  # opening a shared link
    (200, "POST", {"origin": "https://bad.example"}),  # no sign-in to abuse
    (200, "POST", {"cookie": COOKIE}),  # an app or script
    (200, "POST", {}),  # a payment provider's webhook
])
def test_changes_from_other_websites_are_refused(status, method, headers):
    assert call(method, "/api/milavn/circles", **headers)["status"] == status


def test_private_routes_stay_hidden():
    assert call("GET", "/api/milavn/internal/v1/summary")["status"] == 404


def test_log_line_has_the_route_and_time_but_nobody_in_it(capsys):
    call("GET", "/api/milavn/circles/6f1d2c3b-1111-2222-3333-444455556666/members/42")
    line = json.loads(capsys.readouterr().out)
    assert line["route"] == "/circles/:id/members/:id" and line["status"] == 200 and line["service"] == "milavn" and line["ms"] >= 0


def test_a_crash_is_logged_as_an_error(capsys):
    with pytest.raises(RuntimeError):
        call("GET", "/api/milavn/broken")
    assert json.loads(capsys.readouterr().out)["level"] == "error"


def test_latency_report_reads_plain_and_exported_logs(tmp_path, capsys, monkeypatch):
    for ms in range(100):
        common.request_log("milavn", "GET", "/home", 200, ms * 10)
    text = capsys.readouterr().out
    exported = "\n".join(json.dumps({"message": x}) for x in text.splitlines())
    for i, body in enumerate((text, exported)):
        (tmp_path / f"{i}").write_text(body)
        monkeypatch.setattr("sys.argv", ["latency", str(tmp_path / f"{i}")])
        latency.main()
        out = capsys.readouterr().out
        assert "950" in out and "<- slow" in out


def test_vyapar_never_runs_hosted_with_the_keys_written_in_its_code(monkeypatch):
    monkeypatch.setenv("FK_SECRET", "s" * 40)
    monkeypatch.setenv("FK_DB_HOST", "db.example")
    monkeypatch.setenv("PLATFORM_IDENTITY_URL", SITE)
    values = common.settings_for(common.SERVICES["vyapar"])
    keys = [values["VERIFICATION_IDENTIFIER_ENCRYPTION_KEY"], values["PAYMENT_WEBHOOK_SECRET"]]
    assert len(set(keys)) == 2 and all(len(k) == 64 for k in keys)
    monkeypatch.setenv("VYAPAR__PAYMENT_WEBHOOK_SECRET", "from-the-payment-company")
    assert common.settings_for(common.SERVICES["vyapar"])["PAYMENT_WEBHOOK_SECRET"] == "from-the-payment-company"


def test_no_hosted_website_falls_back_to_a_developers_computer():
    """Each website is built with every address it would otherwise take from localhost (Vyapar's bar once was not)."""
    fallback = re.compile(r"process\.env\.(NEXT_PUBLIC_\w+)\s*(?:\?\?|\|\|)\s*[\"'`]https?://localhost")
    services = json.loads((common.ROOT / "vercel.json").read_text(encoding="utf-8"))["services"]
    missing = []
    for name, service in services.items():
        if service["framework"] != "nextjs":
            continue
        web = common.ROOT / service["root"]
        given = set(re.findall(r"(NEXT_PUBLIC_\w+)=", service["buildCommand"]))
        files = [f for folder in ("app", "components", "lib") for f in (web / folder).rglob("*.ts*")]
        assert files
        for file in files:
            needed = set(fallback.findall(file.read_text(encoding="utf-8")))
            missing += [f"{name}: {file.name} needs {v}" for v in sorted(needed - given)]
    assert missing == []
