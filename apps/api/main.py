import hashlib
import os
import secrets
from typing import Annotated, Literal
from uuid import UUID, uuid4

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .database import connect, hosted
from .hosting import throttle
from .policy import LIMIT, diversify, rank

app = FastAPI(title="PawImpact · synthetic sandbox")
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=[
        "pawimpact-brown.vercel.app",
        os.getenv("VERCEL_URL", "localhost"),
        "localhost",
        "127.0.0.1",
    ]
    if hosted()
    else ["127.0.0.1", "localhost", "testserver"],
)


def db(request: Request):
    with connect() as conn:
        if hosted():
            throttle(conn, request)
        yield conn


DB = Annotated[psycopg.Connection, Depends(db, scope="function")]


def check(condition, message="Invalid state", code=409):
    if not condition:
        raise HTTPException(code, message)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def actor(conn: DB, authorization: str = Header("")):
    check(authorization.startswith("Bearer "), "Open a new demo", 401)
    key = digest(authorization[7:])
    row = conn.execute(
        """select room,role,null::uuid as supporter,null::uuid as scope from actors where token=%s and expires>now() and (session_until is null or session_until>now())
        union all select c.room,'donor',u.id,c.id from supporters u join shares s on s.id=u.share
        join campaigns c on c.id=s.campaign where u.token=%s and u.expires>now() and s.revoked is null""",
        (key, key),
    ).fetchone()
    check(row, "Open a new demo", 401)
    return row


Actor = Annotated[dict, Depends(actor)]


def require(user, role):
    check(user["role"] == role, "Role denied", 403)


@app.get("/health/live")
def live():
    return {"mode": "synthetic"}


@app.get("/health/ready")
def ready(conn: DB):
    conn.execute("select 1 from published_cases, discrepancies, supporters limit 0")
    return live()


@app.post("/v1/demo")
def demo(conn: DB):
    room = uuid4()
    tokens = {
        role: secrets.token_urlsafe(32)
        for role in ["shelter", "reviewer", "donor", "sponsor"]
    }
    for role, token in tokens.items():
        conn.execute(
            "insert into actors(token,room,role) values(%s,%s,%s)",
            (digest(token), room, role),
        )
    return tokens


Sen = Annotated[int, Field(strict=True, gt=0, le=LIMIT)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Category = Literal["Food", "Veterinary", "Shelter", "Transport", "General"]


class Milestone(Input):
    weight: int = Field(default=1, ge=1, le=5, strict=True)
    minimum: Sen = 1
    partial: bool = Field(default=True, strict=True)
    label: str = Field(min_length=2, max_length=80)
    amount: Sen


class Draft(Input):
    beneficiary: str = Field(default="Demo shelter", min_length=2, max_length=80)
    category: Category = "General"
    story: str = Field(default="", max_length=1200)
    days: int = Field(default=30, ge=1, le=90, strict=True)
    milestones: list[Milestone] = Field(default_factory=list, max_length=10)

    animal: str = Field(min_length=1, max_length=60)
    species: Literal["Cat", "Dog"]
    purpose: str = Field(min_length=3, max_length=400)
    goal: Sen
    evidence: str = Field(min_length=5, max_length=500)

    @model_validator(mode="after")
    def balanced(self):
        if self.milestones and sum(m.amount for m in self.milestones) != self.goal:
            raise ValueError("Budget items must add up to the goal")
        if (
            any(not c.isprintable() and c not in "\n\t\r" for c in self.evidence)
            or "<" in self.evidence
        ):
            raise ValueError("Use plain text estimates")
        return self

    def params(self):
        return (
            self.animal,
            self.species,
            self.purpose,
            self.goal,
            self.evidence,
            self.beneficiary,
            self.category,
            self.story,
            self.days,
            Jsonb([m.model_dump(exclude_defaults=True) for m in self.milestones]),
        )


@app.post("/v1/shelter/campaigns")
def create(data: Draft, conn: DB, user: Actor):
    require(user, "shelter")
    return conn.execute(
        """insert into campaigns(room,animal,species,purpose,goal,evidence,beneficiary,category,story,days,milestones)
    values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) returning id""",
        (user["room"], *data.params()),
    ).fetchone()


@app.post("/v1/shelter/campaigns/{cid}/revise")
def revise(cid: UUID, conn: DB, user: Actor):
    require(user, "shelter")
    new = conn.execute(
        """insert into campaigns(room,animal,species,purpose,goal,evidence,beneficiary,category,story,days,milestones,parent_id)
    select room,animal,species,purpose,goal,evidence,beneficiary,category,story,days,milestones,id
    from campaigns where id=%s and room=%s and status='rejected' on conflict do nothing returning id""",
        (cid, user["room"]),
    ).fetchone()
    check(new, "No rejected case available for revision")
    return new


@app.get("/v1/work")
def work(conn: DB, user: Actor):
    check(user["role"] in ["shelter", "reviewer"], "Private", 403)
    return conn.execute(
        "select c.*,(select alt from pictures where campaign=c.id) photo_alt,exists(select from paused where campaign=c.id) paused, (select id from shares where campaign=c.id and revoked is null) share_id, (select id from campaigns where parent_id=c.id) revision_id, (select status from published_cases where id=c.id) availability from campaigns c where room=%s and (%s='shelter' or status='submitted') order by created desc",
        (user["room"], user["role"]),
    ).fetchall()


class Decision(Input):
    decision: Literal["published", "rejected"]
    reason: str = Field(min_length=3, max_length=200)


def transition(conn, user, cid, old, new, reason=None):
    row = conn.execute(
        """update campaigns set status=%s, reason=%s,reviewed=case when %s::text is not null then now() end
    where room=%s and id=%s and status=%s returning id""",
        (new, reason, reason, user["room"], cid, old),
    ).fetchone()
    check(row)
    conn.execute(
        "insert into actions(campaign,actor,action) values(%s,%s,%s)",
        (cid, user["role"], new),
    )
    return row


@app.post("/v1/shelter/campaigns/{cid}/submit")
def submit(cid: UUID, conn: DB, user: Actor):
    require(user, "shelter")
    return transition(conn, user, cid, "draft", "submitted")


@app.post("/v1/review/revisions/{cid}/decision")
def review(cid: UUID, data: Decision, conn: DB, user: Actor):
    require(user, "reviewer")
    return transition(conn, user, cid, "submitted", data.decision, data.reason)


@app.get("/v1/campaigns")
def discover(
    conn: DB,
    user: Actor,
    preference: str = "",
    mixed: bool = False,
    offset: int = 0,
    sort: Literal["recommended", "newest", "gap"] = "recommended",
    q: str = "",
    category: str = "",
):
    check(offset >= 0 and len(q) <= 120, "Invalid search", 422)
    rows = conn.execute(
        """select *,(select alt from pictures where campaign=id) photo_alt from published_cases where room=%s and status='published' and (%s::uuid is null or id=%s)
    and (%s='' or category=%s) and strpos(lower(concat_ws(' ',animal,purpose,beneficiary)),lower(%s))>0""",
        (user["room"], user["scope"], user["scope"], category, category, q),
    ).fetchall()
    for row in rows:
        del row["room"]
        row["why"] = (
            "B2-v1 · "
            + ("Species preference, " if preference == row["species"] else "")
            + "remaining share and review recency"
        )
    ordered = sorted(rows, key=lambda r: rank(r, preference))
    if sort != "recommended":
        for row in rows:
            row["why"] = (
                "Newest review" if sort == "newest" else "Largest remaining goal"
            )
        ordered = sorted(
            ordered,
            key=lambda r: (
                -(
                    r["reviewed"].timestamp()
                    if sort == "newest"
                    else r["goal"] - r["raised"]
                ),
                r["id"],
            ),
        )
    elif mixed:
        result = diversify(ordered)
        if result != ordered:
            result[4]["why"] = "B2-v1 · Included to show both species"
        ordered = result
    return ordered[offset : offset + 50]


@app.post("/v1/demo/reset")
def reset(conn: DB, user: Actor):
    require(user, "shelter")
    check(
        not conn.execute(
            "select 1 from memberships where room=%s", (user["room"],)
        ).fetchone(),
        "Managed workspace",
        403,
    )
    conn.execute("update actors set expires=now() where room=%s", (user["room"],))
    conn.execute(
        "update shares set revoked=now() where revoked is null and campaign in (select id from campaigns where room=%s)",
        (user["room"],),
    )
    return demo(conn)


class Edit(Draft):
    version: Sen


@app.patch("/v1/shelter/campaigns/{cid}/draft")
def edit(cid: UUID, data: Edit, conn: DB, user: Actor):
    require(user, "shelter")
    row = conn.execute(
        """update campaigns set animal=%s,species=%s,purpose=%s,goal=%s,evidence=%s,beneficiary=%s,category=%s,story=%s,days=%s,milestones=%s,version=version+1
    where id=%s and room=%s and status='draft' and version=%s returning id,version""",
        (
            *data.params(),
            cid,
            user["room"],
            data.version,
        ),
    ).fetchone()
    check(row, "Draft unavailable or stale. Reload before editing.")
    return row


@app.delete("/v1/shelter/campaigns/{cid}/draft")
def discard(cid: UUID, version: int, conn: DB, user: Actor):
    require(user, "shelter")
    row = conn.execute(
        "delete from campaigns where room=%s and id=%s and version=%s and status='draft' returning id",
        (user["room"], cid, version),
    ).fetchone()
    check(row, "Draft unavailable or stale")
    return row


@app.get("/v1/campaigns/{cid}")
def detail(cid: UUID, conn: DB, user: Actor):
    check(user["scope"] in (None, cid), "Unavailable", 404)
    row = conn.execute(
        "select *,(select alt from pictures where campaign=id) photo_alt from published_cases where id=%s and room=%s",
        (cid, user["room"]),
    ).fetchone()
    check(row, "Unavailable", 404)
    del row["room"]
    return row
