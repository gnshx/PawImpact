"""Scoped campaign communication, review and aggregate dashboards."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import Field

from .funding import Fund
from .main import DB, Actor, Input, check, require
from .policy import award, waterfill

router = APIRouter(prefix="/v1")


class Notice(Input):
    kind: Literal["update", "report"]
    body: str = Field(min_length=5, max_length=400)


class Resolution(Input):
    decision: Literal["publish", "dismiss", "pause", "resume"]
    reason: str = Field(min_length=3, max_length=200)


@router.post("/campaigns/{cid}/messages")
def message(cid: UUID, data: Notice, user: Actor, conn: DB):
    check(user["scope"] in (None, cid), "Unavailable", 404)
    require(user, "shelter" if data.kind == "update" else "donor")
    row = conn.execute(
        """insert into notices(campaign,kind,body)
    select id,%s,%s from campaigns where room=%s and id=%s and status='published' returning id""",
        (data.kind, data.body, user["room"], cid),
    ).fetchone()
    check(row, "Unavailable", 404)
    return row


@router.post("/review/messages/{mid}")
def decide(mid: UUID, data: Resolution, user: Actor, conn: DB):
    require(user, "reviewer")
    row = conn.execute(
        """select n.kind,n.campaign from notices n join campaigns c on n.campaign=c.id
     where n.id=%s and c.room=%s for update of c""",
        (mid, user["room"]),
    ).fetchone()
    check(row, "Unavailable", 404)
    allowed = {
        "update": ["publish", "dismiss"],
        "report": ["pause", "resume", "dismiss"],
    }
    check(data.decision in allowed[row["kind"]], "Invalid decision", 422)
    result = conn.execute(
        "insert into resolutions(notice,decision,reason) values(%s,%s,%s) on conflict do nothing returning notice",
        (mid, data.decision, data.reason),
    ).fetchone()
    check(result, "Already resolved")
    return result


@router.get("/dashboard")
def dashboard(user: Actor, conn: DB):
    query = {
        "donor": """select i.id,c.animal,case when exists(select from simulated_returns where intent=i.id) then 'returned' else i.status end status,i.amount,p.matched,i.campaign from intents i
         join campaigns c on i.campaign=c.id left join postings p on p.intent=i.id
         where i.room=%s and i.supporter is not distinct from %s order by i.expires desc limit 100""",
        "shelter": """select count(*) cases,coalesce(sum(raised),0) total,coalesce(sum(goal-raised),0) gap
        from campaigns where room=%s and status='published'""",
        "reviewer": """select n.id,n.kind,n.body,n.created,c.animal,n.campaign,r.decision,r.reason,
        exists(select from paused where campaign=c.id) paused
        from notices n join campaigns c on c.id=n.campaign left join resolutions r on r.notice=n.id
        where c.room=%s order by r.decided desc nulls first,n.created desc""",
        "sponsor": """select c.animal,sum(-j.sen) matched from journal j join campaigns c on c.id=j.campaign
        where j.room=%s and j.account='sponsor' group by c.id,c.animal order by c.animal""",
    }
    args = (
        (user["room"], user["supporter"])
        if user["role"] == "donor"
        else (user["room"],)
    )
    return conn.execute(query[user["role"]], args).fetchall()


@router.post("/sponsor/preview")
def preview(data: Fund, user: Actor):
    require(user, "sponsor")
    check(data.cap <= data.budget, "Cap exceeds budget", 422)
    single = award(
        2000 * data.ratio // 10000,
        8000,
        data.budget,
        min(data.cap, data.campaign_cap or data.cap),
    )
    ordered = [max(0, min(single, data.budget - i * single)) for i in range(10)]
    balanced = waterfill([single] * 10, data.budget)
    return {"estimate": single, "arrival": ordered, "balanced": balanced}


@router.post("/review/resume/{cid}")
def resume(cid: UUID, data: Resolution, user: Actor, conn: DB):
    require(user, "reviewer")
    check(data.decision == "resume")
    row = conn.execute(
        "select id from campaigns where room=%s and id=%s for update",
        (user["room"], cid),
    ).fetchone()
    check(row, "Unavailable", 404)
    check(
        conn.execute("select 1 from paused where campaign=%s", (cid,)).fetchone(),
        "Already active",
    )
    mid = conn.execute(
        "insert into notices(campaign,kind,body) values(%s,'report','Reviewer follow-up') returning id",
        (cid,),
    ).fetchone()["id"]
    return decide(mid, data, user, conn)


@router.post("/sponsor/milestones")
def milestone_preview(data: Fund, user: Actor, conn: DB):
    from .milestones import reviewed

    require(user, "sponsor")
    check(data.cap <= data.budget, "Cap exceeds budget", 422)
    rows = conn.execute(
        """select category,raised,goal,milestones from published_cases
        where room=%s and status='published' and goal-raised>2000
        and jsonb_array_length(milestones)>0 and (%s='All' or category=%s)
        order by reviewed,id limit 201""",
        (user["room"], data.category, data.category),
    ).fetchall()
    check(len(rows) <= 200, "Select a category with at most 200 itemized cases", 422)
    return reviewed(rows, data)
