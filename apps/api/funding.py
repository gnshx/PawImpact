"""Local simulator. Each intent has one provider event ID and a scoped donor owner."""

import hmac
import secrets
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header
from pydantic import Field

from .destinations import destination
from .main import DB, Actor, Category, Input, Sen, check, digest, require
from .policy import award

router = APIRouter(prefix="/v1")
_key = secrets.token_bytes(32)


class Fund(Input):
    budget: Sen
    cap: Sen
    campaign_cap: Sen | None = None
    ratio: Literal[2500, 5000, 10000] = 10000
    category: Category | Literal["All"] = "All"
    hours: int = Field(default=24, ge=1, le=24, strict=True)


@router.post("/sponsor/funds")
def activate(data: Fund, conn: DB, user: Actor):
    require(user, "sponsor")
    review = conn.execute(
        "select sponsor_approved from memberships where room=%s and role='sponsor' for share",
        (user["room"],),
    ).fetchone()
    check(
        not review or review["sponsor_approved"],
        "Operator approval required for this pilot sponsor",
        403,
    )
    check(data.cap <= data.budget, "Cap exceeds budget", 422)
    row = conn.execute(
        "insert into funds(room,budget,available,cap,campaign_cap,ratio,category,expires) values(%s,%s,%s,%s,%s,%s,%s,now()+%s*interval '1 hour') on conflict do nothing returning available",
        (
            user["room"],
            data.budget,
            data.budget,
            data.cap,
            data.campaign_cap,
            data.ratio,
            data.category,
            data.hours,
        ),
    ).fetchone()
    check(row, "Fund already exists")
    return row


@router.get("/sponsor/funds")
def summary(conn: DB, user: Actor):
    require(user, "sponsor")
    return conn.execute(
        "select budget,available,cap,expires,campaign_cap,ratio,category from funds where room=%s",
        (user["room"],),
    ).fetchone()


class Gift(Input):
    campaign: UUID
    amount: Sen
    currency: Literal["MYR"] = "MYR"


def campaign(conn, room, cid):
    conn.execute(
        "select id from campaigns where room=%s and id=%s for update", (room, cid)
    )
    return conn.execute(
        "select id,category,goal-raised gap,status from published_cases where room=%s and id=%s",
        (room, cid),
    ).fetchone()


def match(conn, room, amount, row):
    fund = conn.execute(
        "select * from funds where room=%s for update", (room,)
    ).fetchone()
    if not fund:
        return 0
    active = conn.execute(
        "select clock_timestamp()<%s as active", (fund["expires"],)
    ).fetchone()["active"]
    if fund["category"] not in ("All", row["category"]):
        return 0
    cap = fund["cap"]
    if fund["campaign_cap"] is not None:
        used = conn.execute(
            "select coalesce(-sum(sen),0)::bigint used from journal where account='sponsor' and campaign=%s",
            (row["id"],),
        ).fetchone()["used"]
        cap = min(cap, max(0, fund["campaign_cap"] - used))
    return award(
        amount * fund["ratio"] // 10000,
        row["gap"] - amount,
        fund["available"],
        cap,
        active,
    )


def owned(conn, user, iid):
    item = conn.execute(
        "select id from intents where id=%s and room=%s and supporter is not distinct from %s",
        (iid, user["room"], user["supporter"]),
    ).fetchone()
    check(item, "Receipt unavailable", 404)


def receipt(conn, room, iid):
    row = conn.execute(
        """select id,stripe_test,status,amount,estimate,matched,campaign,expires,posted,(select created from refunds where intent=id) refunded_at,
    (select recorded from simulated_returns where intent=id) returned_at,
    (select json_build_object('ratio',f.ratio,'category',f.category,'cap',f.cap,'campaign_cap',f.campaign_cap,'expires',f.expires) from funds f where f.room=intents.room) terms from intents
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
    check(user["scope"] in (None, data.campaign), "Campaign unavailable", 404)
    # Serialize idempotency even for requests naming different campaigns.
    conn.execute(
        "select 1 from actors where room=%s and role='donor' for update", (room,)
    )
    prior = conn.execute(
        "select * from intents where room=%s and request_key=%s and supporter is not distinct from %s",
        (room, idempotency_key, user["supporter"]),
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
    estimate = match(conn, room, data.amount, row)
    iid = conn.execute(
        "insert into intents(room,campaign,request_key,amount,estimate,supporter,stripe_test) values(%s,%s,%s,%s,%s,%s,%s) returning id",
        (
            room,
            data.campaign,
            idempotency_key,
            data.amount,
            estimate,
            user["supporter"],
            destination(room) is not None,
        ),
    ).fetchone()["id"]
    return receipt(conn, room, iid)


@router.get("/contributions/{iid}")
def get_receipt(iid: UUID, conn: DB, user: Actor):
    require(user, "donor")
    owned(conn, user, iid)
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
        and row
        and row["status"] == "published"
        and row["gap"] >= amount
    ):
        m = match(conn, room, amount, row)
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
    owned(conn, user, iid)
    check(
        not receipt(conn, user["room"], iid)["stripe_test"],
        "Stripe checkout requires provider confirmation",
    )
    room = user["room"]
    amount = receipt(conn, room, iid)["amount"]
    return settle(conn, room, iid, amount, sign(f"{iid}:MYR:{amount}"))


@router.post("/contributions/{iid}/refund")
def refund(iid: UUID, conn: DB, user: Actor):
    require(user, "donor")
    owned(conn, user, iid)
    check(
        not receipt(conn, user["room"], iid)["stripe_test"],
        "Stripe checkout requires provider confirmation",
    )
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
    owned(conn, user, iid)
    check(
        not receipt(conn, user["room"], iid)["stripe_test"],
        "Stripe checkout requires provider confirmation",
    )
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
        "select issue,id from open_issues where room=%s order by issue,id",
        (user["room"],),
    ).fetchall()


class ReturnReason(Input):
    reason: str = Field(min_length=3, max_length=200)


@router.post("/review/returns/{iid}")
def record_return(iid: UUID, data: ReturnReason, user: Actor, conn: DB):
    require(user, "reviewer")
    result = conn.execute(
        """insert into simulated_returns(intent,reason)
        select i.id,%s from intents i where i.id=%s and i.room=%s and status='review'
        and not exists(select from postings p where p.intent=i.id)
        on conflict do nothing returning recorded""",
        (data.reason, iid, user["room"]),
    ).fetchone()
    check(result, "No unresolved payment", 404)
    return result


@router.get("/review/audit")
def audit(user: Actor, conn: DB):
    require(user, "reviewer")
    return conn.execute(
        """select * from (
    select a.at,c.animal,a.action,c.id,case when a.action in ('published','rejected') then c.reason end reason
    from actions a join campaigns c on c.id=a.campaign where c.room=%s
    union all select l.occurred,c.animal,l.outcome,l.intent,
    case when l.outcome='returned' then r.reason end from activity_log l
    join intents i on i.id=l.intent join campaigns c on i.campaign=c.id
    left join simulated_returns r on r.intent=i.id where i.room=%s
    ) history order by at desc,id limit 100""",
        (user["room"], user["room"]),
    ).fetchall()
