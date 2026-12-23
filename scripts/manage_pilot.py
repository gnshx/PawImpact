"""Operator-only pilot recovery and sponsor review. No public API."""

import argparse
import os
import secrets
from pathlib import Path
from uuid import UUID

from apps.api.database import connect
from apps.api.main import digest


def manage(db, room, role, action, reference):
    if role != "sponsor" and action != "recover":
        raise ValueError("Only sponsor accounts have activation reviews")
    row = db.execute(
        """select m.id,m.credential from memberships m join actors a using(room,role)
    where m.room=%s and m.role=%s and a.expires>now() for update of m""",
        (room, role),
    ).fetchone()
    if not row:
        raise ValueError("Active membership required")
    if action == "approve" and not row["credential"]:
        raise ValueError("Enroll sponsor before review")
    db.execute(
        "insert into operator_actions(room,role,action,reference) values(%s,%s,%s,%s)",
        (room, role, action, reference),
    )
    db.execute(
        "update memberships set sponsor_approved=%s where id=%s",
        (action == "approve", row["id"]),
    )
    if action == "recover":
        code = secrets.token_urlsafe(32)
        db.execute("delete from ceremonies where member=%s", (row["id"],))
        db.execute(
            """update memberships set invite=%s,invite_until=now()+interval '1 hour',
            credential=null,public_key=null,counter=0 where id=%s""",
            (digest(code), row["id"]),
        )
        db.execute(
            "update actors set session_until=now(),token=%s where room=%s and role=%s",
            (digest(secrets.token_urlsafe(32)), room, role),
        )
        return code
    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("room", type=UUID)
    parser.add_argument("role", choices=["donor", "reviewer", "shelter", "sponsor"])
    parser.add_argument("action", choices=["recover", "approve", "suspend"])
    parser.add_argument(
        "reference",
        type=UUID,
        help="Unique reference to the operator's verification record",
    )
    args = parser.parse_args()
    os.umask(0o077)
    with connect() as db:
        code = manage(db, **vars(args))
        if code:
            path = Path("artifacts/invitations") / (str(args.reference) + ".code")
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("x") as out:
                out.write(code)
            print(path)
