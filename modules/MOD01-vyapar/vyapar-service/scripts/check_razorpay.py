"""Are the Razorpay settings ready? Reads vyapar-service/.env, makes one read-only
call to Razorpay, charges nothing and never prints a key.

    .venv/Scripts/python -X utf8 scripts/check_razorpay.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import get_settings  # noqa: E402
from app.integrations.payments.gateway import GatewayUnavailable, RazorpayGateway  # noqa: E402

s = get_settings()
problems = [f"{name.upper()} is not filled in" for name in ("razorpay_key_id", "razorpay_key_secret", "payment_webhook_secret")
            if not getattr(s, name) or getattr(s, name).startswith("CHANGE_ME")]
if s.payment_gateway != "razorpay":
    problems.append(f"PAYMENT_GATEWAY is {s.payment_gateway}; set it to razorpay")
if not s.web_origin.startswith("https://"):
    problems.append("WEB_ORIGIN is not a public https address, so people cannot return after paying")
if not any(p.startswith("RAZORPAY") for p in problems):
    try:
        RazorpayGateway()._request("GET", "/payments?count=1")
        print("Razorpay accepted the keys:", "TEST mode" if s.razorpay_key_id.startswith("rzp_test_") else "LIVE mode, real money")
    except GatewayUnavailable as exc:
        problems.append(f"Razorpay refused the keys or could not be reached ({exc})")
print("\n".join(["Not ready:"] + [f"  - {p}" for p in problems]) if problems else "Ready. Make one small payment to confirm the webhook.")
print("Webhook in the Razorpay dashboard: <public Vyapar API address>/v1/payments/webhook, "
      "events payment_link.paid, payment_link.expired, payment_link.cancelled, refund.processed")
sys.exit(1 if problems else 0)
