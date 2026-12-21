import hashlib
import os
import secrets
from typing import Annotated, Literal
from uuid import UUID, uuid4

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .policy import LIMIT, diversify, rank

app = FastAPI(title="PawImpact · synthetic sandbox")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


def connect():
    return psycopg.connect(
        host="127.0.0.1",
        port=int(os.getenv("PAW_PORT", "55439")),
        user="paw",
        dbname="paw",
        password=os.environ["POSTGRES_PASSWORD"],
        row_factory=dict_row,
    )


def db():
    with connect() as conn:
        yield conn


DB = Annotated[psycopg.Connection, Depends(db, scope="function")]


def check(condition, message="Invalid state", code=409):
    if not condition:
        raise HTTPException(code, message)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def actor(conn: DB, authorization: str = Header("")):
    row = conn.execute(
        "select room,role from actors where token=%s and expires>now()",
        (digest(authorization.removeprefix("Bearer ")),),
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
    conn.execute("select 1 from campaigns limit 0")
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


class Draft(Input):
    animal: str = Field(min_length=1, max_length=60)
    species: Literal["Cat", "Dog"]
    purpose: str = Field(min_length=3, max_length=400)
    goal: Sen
    evidence: str = Field(min_length=5, max_length=500)


@app.post("/v1/shelter/campaigns")
def create(data: Draft, conn: DB, user: Actor):
    require(user, "shelter")
    return conn.execute(
        "insert into campaigns(room,animal,species,purpose,goal,evidence) values(%s,%s,%s,%s,%s,%s) returning id",
        (user["room"], *data.model_dump().values()),
    ).fetchone()


@app.get("/v1/work")
def work(conn: DB, user: Actor):
    check(user["role"] in ["shelter", "reviewer"], "Private", 403)
    return conn.execute(
        "select *,exists(select from paused where campaign=id) paused from campaigns where room=%s and (%s='shelter' or status='submitted') order by id",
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
def discover(conn: DB, user: Actor, preference: str = "", mixed: bool = False):
    rows = conn.execute(
        """select id,animal,species,purpose,goal,raised,reviewed,(select updates from timeline where campaign=id) updates,
    extract(day from now()-reviewed)::int age_days from campaigns
    where room=%s and status='published' and raised<goal and not exists(select from paused where campaign=id)""",
        (user["room"],),
    ).fetchall()
    for row in rows:
        row["why"] = (
            "B2-v1 · "
            + ("Species preference, " if preference == row["species"] else "")
            + "remaining share and review recency"
        )
    ordered = sorted(rows, key=lambda r: rank(r, preference))
    if mixed:
        result = diversify(ordered)
        if result != ordered:
            result[4]["why"] = "B2-v1 · Included to show both species"
        return result[:50]
    return ordered[:50]


@app.post("/v1/demo/reset")
def reset(conn: DB, user: Actor):
    require(user, "shelter")
    conn.execute("update actors set expires=now() where room=%s", (user["room"],))
    return demo(conn)


class Edit(Draft):
    version: Sen


@app.patch("/v1/shelter/campaigns/{cid}/draft")
def edit(cid: UUID, data: Edit, conn: DB, user: Actor):
    require(user, "shelter")
    row = conn.execute(
        """update campaigns set animal=%s,species=%s,purpose=%s,goal=%s,evidence=%s,version=version+1
    where id=%s and room=%s and status='draft' and version=%s returning id,version""",
        (
            data.animal,
            data.species,
            data.purpose,
            data.goal,
            data.evidence,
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
    row = conn.execute(
        "select id,animal,species,purpose,goal,raised,reviewed,(select updates from timeline where campaign=id) updates,status from campaigns where id=%s and room=%s and status='published'",
        (cid, user["room"]),
    ).fetchone()
    check(row, "Unavailable", 404)
    return row
