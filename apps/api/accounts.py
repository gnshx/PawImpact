"""Passkeys for operator-provisioned, single-role synthetic workspaces."""

import json
import os
import secrets
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import webauthn as wa
from fastapi import APIRouter, Header
from pydantic import Field
from webauthn.helpers.exceptions import WebAuthnException
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from .main import DB, Actor, Input, check, digest, hosted

router = APIRouter(prefix="/v1/accounts")
origin = (
    "https://pawimpact-brown.vercel.app"
    if hosted()
    else os.getenv("PAW_PASSKEY_ORIGIN", "http://localhost:3210")
)
rp = urlsplit(origin).hostname
uv = UserVerificationRequirement.REQUIRED


def provision(conn):
    room = uuid4()
    codes = {}
    for role in ("shelter", "reviewer", "sponsor", "donor"):
        code = secrets.token_urlsafe(32)
        codes[role] = code
        conn.execute(
            """insert into actors(token,room,role,expires,session_until)
        values(%s,%s,%s,now()+interval '7 days',now())""",
            (digest(secrets.token_urlsafe(32)), room, role),
        )
        conn.execute(
            "insert into memberships(room,role,invite) values(%s,%s,%s)",
            (room, role, digest(code)),
        )
    return {"room": str(room), "codes": codes}


class Begin(Input):
    invite: str = Field(default="", max_length=64)


class Finish(Input):
    ceremony: UUID
    credential: dict


@router.post("/begin")
def begin(data: Begin, conn: DB):
    member = None
    if data.invite:
        row = conn.execute(
            "select id,role from memberships where invite=%s and invite_until>now()",
            (digest(data.invite),),
        ).fetchone()
        check(row, "Invalid or expired invitation", 403)
        member = row["id"]
        options = wa.generate_registration_options(
            rp_id=rp,
            rp_name="PawImpact",
            user_name=f"{row['role']} {str(member)[:8]}",
            user_id=member.bytes,
            authenticator_selection=AuthenticatorSelectionCriteria(
                resident_key=ResidentKeyRequirement.REQUIRED,
                require_resident_key=True,
                user_verification=uv,
            ),
        )
    else:
        options = wa.generate_authentication_options(rp_id=rp, user_verification=uv)
    cid = conn.execute(
        "insert into ceremonies(member,challenge) values(%s,%s) returning id",
        (member, options.challenge),
    ).fetchone()["id"]
    return {"ceremony": cid, "options": json.loads(wa.options_to_json(options))}


@router.post("/finish")
def finish(data: Finish, conn: DB):
    flow = conn.execute(
        "delete from ceremonies where id=%s and expires>now() returning *",
        (data.ceremony,),
    ).fetchone()
    check(flow, "Request expired", 403)
    cid = data.credential.get("id")
    check(isinstance(cid, str) and 0 < len(cid) < 2048, "Invalid passkey", 403)
    if flow["member"]:
        row = conn.execute(
            "select * from memberships where id=%s and invite is not null and invite_until>now() for update",
            (flow["member"],),
        ).fetchone()
    else:
        row = conn.execute(
            "select * from memberships where credential=%s for update", (cid,)
        ).fetchone()
    check(row, "Passkey unavailable", 403)
    args = {
        "credential": data.credential,
        "expected_rp_id": rp,
        "expected_origin": origin,
        "expected_challenge": bytes(flow["challenge"]),
        "require_user_verification": True,
    }
    try:
        if flow["member"]:
            reg = wa.verify_registration_response(**args)
            check(
                wa.helpers.bytes_to_base64url(reg.credential_id) == cid,
                "Invalid credential",
                403,
            )
            conn.execute(
                "update memberships set invite=null,credential=%s,public_key=%s,counter=%s where id=%s",
                (cid, reg.credential_public_key, reg.sign_count, row["id"]),
            )
        else:
            auth = wa.verify_authentication_response(
                **args,
                credential_public_key=bytes(row["public_key"]),
                credential_current_sign_count=row["counter"],
            )
            conn.execute(
                "update memberships set counter=%s where id=%s",
                (auth.new_sign_count, row["id"]),
            )
    except (WebAuthnException, ValueError, TypeError, KeyError):
        check(False, "Passkey verification failed", 403)
    token = secrets.token_urlsafe(32)
    changed = conn.execute(
        """update actors set token=%s,session_until=least(expires,now()+interval '1 hour')
      where room=%s and role=%s and expires>now() returning session_until""",
        (digest(token), row["room"], row["role"]),
    ).fetchone()
    check(changed, "Workspace expired", 403)
    return {"role": row["role"], "token": token, "until": changed["session_until"]}


@router.post("/logout")
def logout(conn: DB, user: Actor, authorization: str = Header("")):
    conn.execute(
        "update actors set session_until=now() where token=%s and session_until is not null",
        (digest(authorization[7:]),),
    )
    return {"signed_out": True}


@router.get("/sponsor")
def sponsor_status(conn: DB, user: Actor):
    check(user["role"] == "sponsor", "Role denied", 403)
    row = conn.execute(
        "select sponsor_approved from memberships where room=%s and role='sponsor'",
        (user["room"],),
    ).fetchone()
    check(row, "Managed workspace required", 403)
    return {"approved": row["sponsor_approved"]}
