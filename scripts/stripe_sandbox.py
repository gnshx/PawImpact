"""Register the dedicated PawImpact sandbox endpoint once, without printing secrets."""

import os
from pathlib import Path

import stripe

URL = "https://pawimpact-brown.vercel.app/v1/stripe/webhook"


def register(api, path):
    if path.exists():
        raise SystemExit("Local webhook secret already exists.")
    if any(item.url == URL for item in api.webhook_endpoints.list().auto_paging_iter()):
        raise SystemExit(
            "Endpoint already exists. Retrieve its signing secret in Stripe."
        )
    endpoint = api.webhook_endpoints.create(
        {
            "url": URL,
            "enabled_events": ["checkout.session.completed"],
            "description": "PawImpact sandbox",
        },
        options={"idempotency_key": "pawimpact-test-webhook-v1"},
    )
    if endpoint.livemode or not endpoint.secret.startswith("whsec_"):
        raise SystemExit("Unexpected webhook response.")
    with path.open("x") as out:
        out.write(endpoint.secret)
    print(
        "Registered sandbox endpoint. Signing secret saved in the private host-access folder."
    )


if __name__ == "__main__":
    os.umask(0o077)
    key = os.getenv("STRIPE_SECRET_KEY", "")
    if not key.startswith("sk_test_"):
        raise SystemExit("Set a sandbox secret key in the private environment first.")
    folder = Path(__file__).resolve().parents[1] / "artifacts" / "host-access"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        register(stripe.StripeClient(key).v1, folder / "STRIPE_WEBHOOK_SECRET")
    except stripe.StripeError:
        raise SystemExit(
            "Stripe sandbox registration failed. Check credentials and permissions."
        ) from None
