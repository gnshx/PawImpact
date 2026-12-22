"""Explicitly shared published cases. Guest keys are scoped to one campaign."""

import secrets
from uuid import UUID

from fastapi import APIRouter

from .main import DB, Actor, check, digest, require

router = APIRouter(prefix="/v1")


@router.post("/shelter/campaigns/{cid}/share")
def share(cid: UUID, user: Actor, conn: DB):
    require(user, "shelter")
    row = conn.execute(
        """insert into shares(campaign)
      select id from published_cases where room=%s and id=%s and status='published'
      on conflict (campaign) where revoked is null do update set campaign=excluded.campaign returning id""",
        (user["room"], cid),
    ).fetchone()
    check(row, "Only open cases can be shared")
    return row


@router.post("/shelter/campaigns/{cid}/revoke")
def revoke(cid: UUID, user: Actor, conn: DB):
    require(user, "shelter")
    row = conn.execute(
        """update shares set revoked=now() from campaigns c
      where c.id=campaign and campaign=%s and c.room=%s and revoked is null returning shares.id""",
        (cid, user["room"]),
    ).fetchone()
    check(row, "Link unavailable", 404)
    return row


@router.post("/shared/{link}")
def join(link: UUID, conn: DB):
    token = secrets.token_urlsafe(32)
    row = conn.execute(
        """insert into supporters(token,share,expires)
    select %s,s.id,a.expires from shares s join campaigns c on c.id=s.campaign
    join actors a on a.room=c.room and role='shelter'
    where s.id=%s and s.revoked is null and a.expires>now()
    returning (select campaign from shares where id=%s) as campaign,expires""",
        (digest(token), link, link),
    ).fetchone()
    check(row, "This link is unavailable or expired.", 404)
    return {**row, "token": token}


@router.get("/widget/{link}")
def widget(link: UUID, conn: DB):
    """No identifiers, capabilities, personal details or evidence in response."""
    from fastapi.encoders import jsonable_encoder
    from fastapi.responses import JSONResponse

    row = conn.execute(
        """select c.animal,c.goal,c.raised,c.status,c.deadline,
        case when f.available>0 and f.expires>now() and f.category in ('All',c.category)
        then f.ratio else 0 end ratio
        from shares s join published_cases c on s.campaign=c.id
        join actors a on a.room=c.room and a.role='shelter'
        left join funds f on f.room=c.room
        where s.id=%s and s.revoked is null and a.expires>now()""",
        (link,),
    ).fetchone()
    return JSONResponse(
        jsonable_encoder(row),
        status_code=200 if row else 404,
        headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"},
    )


@router.post("/community")
def community(links: list[UUID], conn: DB):
    """Resolve only explicit share capabilities. Keep them out of query logs."""
    check(0 < len(links) <= 10, "Choose one to ten links")
    return conn.execute(
        """select s.id,c.animal,c.goal,c.raised,c.status,
        exists(select 1 from intents i join postings p on p.intent=i.id
          left join refunds r on r.intent=i.id
          where i.campaign=c.id and p.matched>0 and r.intent is null) matched,
        coalesce(c.status='published' and c.deadline>now() and f.available>0
        and f.expires>now() and f.category in ('All',c.category),false) eligible
        from shares s join published_cases c on s.campaign=c.id
        join actors a on a.room=c.room and a.role='shelter'
        left join funds f on f.room=c.room
        where s.id=any(%s::uuid[]) and s.revoked is null and a.expires>now()
        order by s.id""",
        (links,),
    ).fetchall()
