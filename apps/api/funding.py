"""Local simulator. Each intent has one provider event ID and one donor per room."""

import hmac
import secrets
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header

from .main import DB, Actor, Input, Sen, check, digest, require
from .policy import award

router = APIRouter(prefix="/v1")
_key = secrets.token_bytes(32)


class Fund(Input):
    budget: Sen
    cap: Sen


@router.post("/sponsor/funds")
def activate(data: Fund, conn: DB, user: Actor):
    require(user, "sponsor")
    check(data.cap <= data.budget, "Cap exceeds budget", 422)
    row = conn.execute(
        "insert into funds(room,budget,available,cap) values(%s,%s,%s,%s) on conflict do nothing returning available",
        (user["room"], data.budget, data.budget, data.cap),
    ).fetchone()
    check(row, "Fund already exists")
    return row


@router.get("/sponsor/funds")
def summary(conn: DB, user: Actor):
    require(user, "sponsor")
    return conn.execute(
        "select budget,available,cap,expires from funds where room=%s", (user["room"],)
    ).fetchone()


class Gift(Input):
    campaign: UUID
    amount: Sen
    currency: Literal["MYR"] = "MYR"


def campaign(conn, room, cid):
    row = conn.execute(
        "select goal-raised gap,status from campaigns where room=%s and id=%s for update",
        (room, cid),
    ).fetchone()

    if (
        row
        and conn.execute("select 1 from paused where campaign=%s", (cid,)).fetchone()
    ):
        row["status"] = "paused"
    return row


def match(conn, room, amount, gap):
    fund = conn.execute(
        "select * from funds where room=%s for update", (room,)
    ).fetchone()
    if not fund:
        return 0
    active = conn.execute(
        "select clock_timestamp()<%s as active", (fund["expires"],)
    ).fetchone()["active"]
    return award(amount, gap - amount, fund["available"], fund["cap"], active)


def receipt(conn, room, iid):
    row = conn.execute(
        """select id,status,amount,estimate,matched,campaign,expires from intents
    left join postings on intent=id where room=%s and id=%s""",
        (room, iid),
    ).fetchone()
    check(row, "Receipt unavailable", 404)
    return row


@router.post("/contributions/intents")
def intent(
    data: Gift, conn: DB, user: Actor, idempotency_key: Annotated[UUID, Header()]
):
    require(user, "donor")
    room = user["room"]
    # Serialize idempotency even for requests naming different campaigns.
    conn.execute(
        "select 1 from actors where room=%s and role='donor' for update", (room,)
    )
    prior = conn.execute(
        "select * from intents where room=%s and request_key=%s",
        (room, idempotency_key),
    ).fetchone()
    if prior:
        check(
            (prior["campaign"], prior["amount"]) == (data.campaign, data.amount),
            "Key already used",
        )
        return receipt(conn, room, prior["id"])
    row = campaign(conn, room, data.campaign)
    check(
        row and row["status"] == "published" and row["gap"] >= data.amount,
        "Campaign unavailable or amount exceeds gap",
    )
    estimate = match(conn, room, data.amount, row["gap"])
    iid = conn.execute(
        "insert into intents(room,campaign,request_key,amount,estimate) values(%s,%s,%s,%s,%s) returning id",
        (room, data.campaign, idempotency_key, data.amount, estimate),
    ).fetchone()["id"]
    return receipt(conn, room, iid)


@router.get("/contributions/{iid}")
def get_receipt(iid: UUID, conn: DB, user: Actor):
    require(user, "donor")
    return receipt(conn, user["room"], iid)


def sign(payload):
    return hmac.digest(_key, payload.encode(), "sha256")


def settle(conn, room, iid, amount, signature):
    payload = f"{iid}:MYR:{amount}"
    check(hmac.compare_digest(sign(payload), signature), "Invalid event", 403)
    item = conn.execute(
        "select * from intents where room=%s and id=%s for update", (room, iid)
    ).fetchone()
    check(item, "Unknown intent", 404)
    fingerprint = digest(payload)
    old = conn.execute(
        "select payload_hash from events where intent=%s", (iid,)
    ).fetchone()
    if old:
        if old["payload_hash"] != fingerprint:
            conn.execute(
                "insert into conflicts values(%s,%s) on conflict do nothing",
                (iid, fingerprint),
            )
            return {"status": "conflict"}
        return receipt(conn, room, iid)
    conn.execute(
        "insert into events(intent,payload_hash) values(%s,%s)", (iid, fingerprint)
    )
    row = campaign(conn, room, item["campaign"])
    state = "review"
    if (
        amount == item["amount"]
        and row["status"] == "published"
        and row["gap"] >= amount
    ):
        m = match(conn, room, amount, row["gap"])
        if conn.execute(
            "select clock_timestamp()<%s ok", (item["expires"],)
        ).fetchone()["ok"]:
            # A locked debit reserves the award until the posting commits.
            if m:
                conn.execute(
                    "update funds set available=available-%s where room=%s", (m, room)
                )
            conn.execute(
                "insert into postings(intent,direct,matched) values(%s,%s,%s)",
                (iid, amount, m),
            )
            conn.execute(
                "update campaigns set raised=raised+%s where id=%s",
                (amount + m, item["campaign"]),
            )
            state = "confirmed"
    conn.execute("update intents set status=%s where id=%s", (state, iid))
    conn.execute("insert into outbox(intent,outcome) values(%s,%s)", (iid, state))
    return receipt(conn, room, iid)


@router.post("/contributions/{iid}/simulate")
def simulate(iid: UUID, conn: DB, user: Actor):
    require(user, "donor")
    room = user["room"]
    amount = receipt(conn, room, iid)["amount"]
    return settle(conn, room, iid, amount, sign(f"{iid}:MYR:{amount}"))


@router.post("/contributions/{iid}/refund")
def refund(iid: UUID, conn: DB, user: Actor):
    require(user, "donor")
    room = user["room"]
    item = conn.execute(
        """select campaign,status,direct,matched from intents left join postings on intent=id
       where room=%s and id=%s for update of intents""",
        (room, iid),
    ).fetchone()
    check(item, "Receipt unavailable", 404)
    if item["status"] == "refunded":
        return receipt(conn, room, iid)
    check(item["status"] == "confirmed", "Only confirmed contributions can be reversed")
    campaign(conn, room, item["campaign"])
    if item["matched"]:
        conn.execute(
            "update funds set available=available+%s where room=%s",
            (item["matched"], room),
        )
    conn.execute("insert into refunds(intent) values(%s)", (iid,))
    conn.execute(
        "update campaigns set raised=raised-%s where id=%s",
        (item["direct"] + item["matched"], item["campaign"]),
    )
    conn.execute("update intents set status='refunded' where id=%s", (iid,))
    return receipt(conn, room, iid)


@router.post("/contributions/{iid}/decline")
def decline(iid: UUID, conn: DB, user: Actor):
    require(user, "donor")
    room = user["room"]
    item = conn.execute(
        "select status from intents where room=%s and id=%s for update", (room, iid)
    ).fetchone()
    check(item, "Receipt unavailable", 404)
    check(item["status"] in ("pending", "failed"))
    if item["status"] == "pending":
        conn.execute(
            "insert into events(intent,payload_hash) values(%s,%s)",
            (iid, digest(f"{iid}:decline")),
        )
        conn.execute("update intents set status='failed' where id=%s", (iid,))
        conn.execute("insert into outbox(intent,outcome) values(%s,'failed')", (iid,))
    return receipt(conn, room, iid)


@router.post("/review/reconciliation/run")
def reconcile(conn: DB, user: Actor):
    require(user, "reviewer")
    return conn.execute(
        "select issue,id from discrepancies where room=%s order by issue,id",
        (user["room"],),
    ).fetchall()
