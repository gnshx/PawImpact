"""Opt-in Stripe sandbox. Never accept a production key or a live event."""

import os
from urllib.parse import urlsplit
from uuid import UUID

import stripe
from fastapi import APIRouter, Header, Request
from starlette.concurrency import run_in_threadpool

from .destinations import destination
from .funding import get_receipt, settle, sign
from .main import DB, Actor, check

router = APIRouter(prefix="/v1/stripe")


def config():
    key = os.getenv("STRIPE_SECRET_KEY", "")
    secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")
    origin = os.getenv("PAW_CHECKOUT_ORIGIN", "").rstrip("/")
    url = urlsplit(origin)
    check(
        os.getenv("PAW_STRIPE_TEST") == "1"
        and key.startswith("sk_test_")
        and secret.startswith("whsec_")
        and (
            url.scheme == "https"
            or (url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1"))
        )
        and url.hostname
        and not url.username
        and not url.path
        and not url.query
        and not url.fragment,
        "Stripe sandbox unavailable",
        503,
    )
    return key, secret, origin


@router.post("/checkout/{iid}")
def checkout(iid: UUID, conn: DB, user: Actor):
    key, _, origin = config()
    row = get_receipt(iid, conn, user)
    check(row["stripe_test"] and row["status"] == "pending", "Unavailable checkout")
    check(
        conn.execute("select now()<%s ok", (row["expires"],)).fetchone()["ok"],
        "Expired receipt",
    )
    account = destination(user["room"])
    check(account, "No approved test destination", 403)
    target = origin + "/?stripe=return"
    try:
        session = stripe.StripeClient(
            key, http_client=stripe.RequestsClient(timeout=8)
        ).v1.checkout.sessions.create(
            {
                "mode": "payment",
                "payment_intent_data": {"transfer_data": {"destination": account}},
                "payment_method_types": ["card"],
                "client_reference_id": str(iid),
                "success_url": target,
                "cancel_url": target,
                "line_items": [
                    {
                        "quantity": 1,
                        "price_data": {
                            "currency": "myr",
                            "unit_amount": row["amount"],
                            "product_data": {"name": "PawImpact sandbox contribution"},
                        },
                    }
                ],
            },
            options={"idempotency_key": "paw-" + str(iid)},
        )
    except stripe.StripeError:
        check(
            False, "Stripe test checkout unavailable. Check the amount and retry.", 502
        )
    check(
        session.livemode is False
        and session.id.startswith("cs_test_")
        and session.url
        and session.url.startswith("https://checkout.stripe.com/"),
        "Invalid sandbox response",
        502,
    )
    check(
        conn.execute(
            """update intents set checkout_session=%s where id=%s and status='pending'
        and (checkout_session is null or checkout_session=%s) returning id""",
            (session.id, iid, session.id),
        ).fetchone(),
        "Checkout unavailable",
    )
    return {"url": session.url}


def post_payment(conn, obj):
    row = conn.execute(
        "select id,room,amount from intents where stripe_test and checkout_session=%s for update",
        (obj["id"],),
    ).fetchone()
    check(
        row
        and obj.get("client_reference_id") == str(row["id"])
        and obj.get("currency") == "myr"
        and obj.get("amount_total") == row["amount"],
        "Checkout mismatch",
        400,
    )
    iid, amount = row["id"], row["amount"]
    settle(conn, row["room"], iid, amount, sign(f"{iid}:MYR:{amount}"))


@router.post("/webhook")
async def webhook(request: Request, conn: DB, stripe_signature: str = Header("")):
    _, secret, _ = config()
    try:
        event = stripe.Webhook.construct_event(
            await request.body(), stripe_signature, secret
        )
    except (ValueError, stripe.SignatureVerificationError, KeyError):
        check(False, "Invalid Stripe event", 400)
    check(event.livemode is False, "Live payments disabled", 400)
    if event.type == "checkout.session.completed":
        obj = event.data.object
        check(
            obj.livemode is False
            and obj.mode == "payment"
            and obj.payment_status == "paid",
            "Unpaid checkout",
            400,
        )
        await run_in_threadpool(post_payment, conn, obj.to_dict())
    return {"received": True}
