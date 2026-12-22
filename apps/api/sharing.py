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
