import hmac
import json
import time
from types import SimpleNamespace

from apps.api.main import connect
from apps.api.test_flow import client, publish, room, start


def test_checkout(monkeypatch):
    monkeypatch.setenv("PAW_STRIPE_TEST", "1")
    monkeypatch.setenv("PAW_CHECKOUT_ORIGIN", "http://localhost:3210")
    secret = "whsec_local_fixture"
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", secret)
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_live_invalid")
    u = room()
    cid = publish(u)
    with connect() as db:
        rid = str(
            db.execute("select room from campaigns where id=%s", (cid,)).fetchone()[
                "room"
            ]
        )
    monkeypatch.setenv(
        "PAW_CONNECT_TEST_ACCOUNTS", json.dumps({rid: "acct_shelterFixture"})
    )
    other = room()
    assert not start(other, publish(other), 2000).json()["stripe_test"]
    iid = start(u, cid, 2000).json()["id"]
    path = "/v1/stripe/checkout/" + iid
    receipt = "/v1/contributions/" + iid
    assert client.post(path, headers=u["donor"]).status_code == 503
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_fixture")
    assert client.post(path, headers=room()["donor"]).status_code == 404
    for action in ("simulate", "decline", "refund"):
        assert (
            client.post(receipt + "/" + action, headers=u["donor"]).status_code == 409
        )
    sid = "cs_test_" + iid

    def create(self, params, options):
        assert params["line_items"][0]["price_data"]["unit_amount"] == 2000
        assert options["idempotency_key"] == "paw-" + iid
        assert (
            params["payment_intent_data"]["transfer_data"]["destination"]
            == "acct_shelterFixture"
        )
        return SimpleNamespace(
            id=sid, livemode=False, url="https://checkout.stripe.com/test"
        )

    import stripe

    service = type(stripe.StripeClient("sk_test_fixture").v1.checkout.sessions)
    monkeypatch.setattr(service, "create", create)
    for _ in range(2):
        client.post(path, headers=u["donor"]).raise_for_status()

    def send(valid=True, **overrides):
        obj = {
            "id": sid,
            "object": "checkout.session",
            "mode": "payment",
            "payment_status": "paid",
            "client_reference_id": iid,
            "amount_total": 2000,
            "currency": "myr",
            "livemode": False,
        }
        obj.update(overrides)
        data = json.dumps(
            {
                "id": "evt_test",
                "object": "event",
                "type": "checkout.session.completed",
                "livemode": False,
                "data": {"object": obj},
            }
        )
        t = int(time.time())
        sig = hmac.digest(secret.encode(), f"{t}.{data}".encode(), "sha256").hex()
        return client.post(
            "/v1/stripe/webhook",
            content=data,
            headers={
                "stripe-signature": f"t={t},v1={sig}" if valid else "invalid",
                "content-type": "application/json",
            },
        )

    assert send(False).status_code == 400
    for bad in (
        {"currency": "usd"},
        {"amount_total": 1},
        {"livemode": True},
        {"payment_status": "unpaid"},
        {"id": "cs_test_unknown"},
    ):
        assert send(**bad).status_code == 400
    assert client.get(receipt, headers=u["donor"]).json()["status"] == "pending"
    send().raise_for_status()
    send().raise_for_status()
    assert client.get(receipt, headers=u["donor"]).json()["status"] == "confirmed"


def test_webhook_registration(tmp_path):
    import pytest

    from scripts.stripe_sandbox import URL, register

    def create(params, options):
        assert params["url"] == URL and params["enabled_events"] == [
            "checkout.session.completed"
        ]
        return SimpleNamespace(livemode=False, secret="whsec_fixture")

    api = SimpleNamespace(
        webhook_endpoints=SimpleNamespace(
            list=lambda: SimpleNamespace(auto_paging_iter=lambda: iter([])),
            create=create,
        )
    )
    target = tmp_path / "signing"
    register(api, target)
    assert target.read_text() == "whsec_fixture"
    with pytest.raises(SystemExit):
        register(api, target)
