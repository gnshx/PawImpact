import secrets
from uuid import uuid4

from apps.api.accounts import provision
from apps.api.database import connect
from apps.api.main import digest
from apps.api.test_flow import client
from scripts.manage_pilot import manage


def test_recover_and_review():
    key = secrets.token_urlsafe(32)
    with connect() as db:
        pilot = provision(db)
        room = pilot["room"]
        db.execute(
            "update actors set token=%s,session_until=expires where room=%s and role='sponsor'",
            (digest(key), room),
        )
    headers = {"Authorization": "Bearer " + key}

    def activate():
        return client.post(
            "/v1/sponsor/funds", headers=headers, json={"budget": 5000, "cap": 1000}
        )

    assert activate().status_code == 403
    path = "/v1/accounts/sponsor"
    assert not client.get(path, headers=headers).json()["approved"]
    assert (
        client.post(path, headers=headers, json={"approved": True}).status_code == 405
    )
    code = pilot["codes"]["sponsor"]
    client.post("/v1/accounts/begin", json={"invite": code}).raise_for_status()
    with connect() as db:
        new = manage(db, room, "sponsor", "recover", uuid4())
        assert not db.execute(
            "select 1 from ceremonies join memberships on member=memberships.id where room=%s",
            (room,),
        ).fetchone()
    assert client.get(path, headers=headers).status_code == 401
    assert client.post("/v1/accounts/begin", json={"invite": code}).status_code == 403
    client.post("/v1/accounts/begin", json={"invite": new}).raise_for_status()
    with connect() as db:
        db.execute(
            "update memberships set credential=%s,invite=null where room=%s and role='sponsor'",
            (str(uuid4()), room),
        )
        db.execute(
            "update actors set token=%s,session_until=expires where room=%s and role='sponsor'",
            (digest(key), room),
        )
        manage(db, room, "sponsor", "approve", uuid4())
    assert client.get(path, headers=headers).json()["approved"]
    activate().raise_for_status()
    with connect() as db:
        manage(db, room, "sponsor", "suspend", uuid4())
    assert activate().status_code == 403
