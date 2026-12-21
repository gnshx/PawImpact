import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from apps.api.funding import settle, sign
from apps.api.main import connect
from apps.api.server import app

client = TestClient(app)
case = json.loads(Path("fixtures/synthetic/case.json").read_text())
draft = {k: case[k] for k in ("animal", "species", "purpose", "goal", "evidence")}


def room():
    return {
        k: {"Authorization": "Bearer " + v}
        for k, v in client.post("/v1/demo").json().items()
    }


def publish(users, goal=10000):
    cid = client.post(
        "/v1/shelter/campaigns", headers=users["shelter"], json={**draft, "goal": goal}
    ).json()["id"]
    assert not any(
        c["id"] == cid
        for c in client.get("/v1/campaigns", headers=users["donor"]).json()
    )
    assert client.post(
        f"/v1/shelter/campaigns/{cid}/submit", headers=users["shelter"]
    ).is_success
    url = f"/v1/review/revisions/{cid}/decision"
    body = {"decision": "published", "reason": "Estimate checked"}
    assert client.post(url, headers=users["shelter"], json=body).status_code == 403
    assert client.post(url, headers=users["reviewer"], json=body).is_success
    rows = client.get("/v1/campaigns", headers=users["donor"]).json()
    assert all("evidence" not in r and r["why"] for r in rows)
    assert any(r["id"] == cid for r in rows)
    return cid


def test_scope():
    users = room()
    assert client.get("/health/ready").is_success
    assert client.get("/v1/work").status_code == 401
    assert (
        client.post(
            "/v1/shelter/campaigns",
            headers=users["shelter"],
            json={**draft, "goal": -1},
        ).status_code
        == 422
    )
    publish(users)
    assert client.get("/v1/work", headers=users["donor"]).status_code == 403
    assert client.get("/v1/work", headers=room()["shelter"]).json() == []


def start(users, cid, amount, key=None):
    return client.post(
        "/v1/contributions/intents",
        headers={**users["donor"], "Idempotency-Key": key or str(uuid4())},
        json={"campaign": cid, "amount": amount},
    )


def confirm(users, iid):
    return client.post(
        f"/v1/contributions/{iid}/simulate", headers=users["donor"]
    ).json()


def sponsor(users, budget):
    assert client.post(
        "/v1/sponsor/funds",
        headers=users["sponsor"],
        json={"budget": budget, "cap": 1000},
    ).is_success


def test_replay():
    users = room()
    cid = publish(users)
    sponsor(users, 5000)
    key = str(uuid4())
    iid = start(users, cid, 2000, key).json()["id"]
    assert start(users, cid, 2000, key).json()["id"] == iid
    assert start(users, cid, 1999, key).status_code == 409
    with ThreadPoolExecutor(5) as pool:
        results = list(pool.map(lambda _: confirm(users, iid), range(5)))
    assert all(
        r == results[0] and r["matched"] == 1000 and r["status"] == "confirmed"
        for r in results
    )
    assert (
        client.get("/v1/sponsor/funds", headers=users["sponsor"]).json()["available"]
        == 4000
    )
    assert client.get("/v1/work", headers=users["shelter"]).json()[0]["raised"] == 3000
    assert (
        client.get(f"/v1/contributions/{iid}", headers=room()["donor"]).status_code
        == 404
    )
    with connect() as conn:
        assert conn.execute(
            "select count(*) n,sum(sen) balance from ledger where intent=%s", (iid,)
        ).fetchone() == {"n": 3, "balance": 0}
        workspace = conn.execute(
            "select room from intents where id=%s", (iid,)
        ).fetchone()["room"]
        with pytest.raises(HTTPException):
            settle(conn, workspace, iid, 2000, b"bad")
        assert (
            settle(conn, workspace, iid, 3000, sign(f"{iid}:MYR:3000"))["status"]
            == "conflict"
        )
        assert (
            conn.execute(
                "select count(*) n from postings where intent=%s", (iid,)
            ).fetchone()["n"]
            == 1
        )


@pytest.mark.parametrize("trial", range(3))
def test_contention(trial):
    users = room()
    sponsor(users, 1000)
    ids = [start(users, publish(users), 800).json()["id"] for _ in range(2)]
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda iid: confirm(users, iid)["matched"], ids)) == [
            200,
            800,
        ]


def test_capacity():
    users = room()
    sponsor(users, 1000)
    cid = publish(users, 500)
    a, b = [start(users, cid, 400).json()["id"] for _ in range(2)]
    assert confirm(users, a)["matched"] == 100
    assert confirm(users, b)["status"] == "review"
    assert not client.get("/v1/campaigns", headers=users["donor"]).json()
    assert start(users, cid, 1).status_code == 409


def test_immutable_snapshot():
    users = room()
    cid = publish(users)
    with (
        pytest.raises(psycopg.errors.RaiseException, match="immutable snapshot"),
        connect() as conn,
    ):
        conn.execute("update campaigns set purpose='Changed' where id=%s", (cid,))


def test_expiry():
    users = room()
    sponsor(users, 5000)
    cid = publish(users)
    a, b = [start(users, cid, 2000).json()["id"] for _ in range(2)]
    with connect() as conn:
        conn.execute("update intents set expires=now() where id=%s", (a,))
        conn.execute(
            "update funds set expires=now() where room=(select room from campaigns where id=%s)",
            (cid,),
        )
    assert confirm(users, a)["status"] == "review"
    assert confirm(users, b)["matched"] == 0
    assert client.get("/v1/work", headers=users["shelter"]).json()[0]["raised"] == 2000


def test_no_sponsor():
    users = room()
    cid = publish(users)
    iid = start(users, cid, 10000).json()["id"]
    result = confirm(users, iid)
    assert result["status"] == "confirmed" and result["matched"] == 0
    assert client.get("/v1/campaigns", headers=users["donor"]).json() == []


def test_private_upload():
    users = room()

    def upload(body, mime="text/plain"):
        return client.post(
            "/v1/assets/uploads",
            headers={**users["shelter"], "content-type": mime},
            content=body,
        )

    assert upload(b"x" * 2001).status_code == 413
    assert upload(b"hello", "image/png").status_code == 415
    for bad in [b"abcde\x00", b"<html>", b"\xfftext"]:
        assert upload(bad).status_code == 422
    asset = upload(b"synthetic estimate").json()["id"]
    url = "/v1/assets/" + asset
    assert client.get(url, headers=users["shelter"]).text == "synthetic estimate"
    assert client.get(url, headers=users["donor"]).status_code == 403
    assert client.get(url, headers=room()["shelter"]).status_code == 404
    with connect() as conn:
        conn.execute("update evidence_objects set expires=now() where id=%s", (asset,))
    assert client.get(url, headers=users["shelter"]).status_code == 404


def test_reset():
    users = room()
    assert client.post("/v1/demo/reset", headers=users["donor"]).status_code == 403
    fresh = client.post("/v1/demo/reset", headers=users["shelter"]).json()
    assert client.get("/v1/campaigns", headers=users["donor"]).status_code == 401
    assert (
        client.get(
            "/v1/work", headers={"Authorization": "Bearer " + fresh["shelter"]}
        ).json()
        == []
    )


def test_draft_version():
    users = room()
    cid = client.post(
        "/v1/shelter/campaigns", headers=users["shelter"], json=draft
    ).json()["id"]
    url = f"/v1/shelter/campaigns/{cid}/draft"
    body = {**draft, "version": 1, "animal": "Pip"}
    assert client.get(f"/v1/campaigns/{cid}", headers=users["donor"]).status_code == 404
    assert client.patch(url, headers=room()["shelter"], json=body).status_code == 409
    assert client.patch(url, headers=users["shelter"], json=body).json()["version"] == 2
    assert client.patch(url, headers=users["shelter"], json=body).status_code == 409
    assert (
        client.delete(url + "?version=1", headers=users["shelter"]).status_code == 409
    )
    assert client.delete(url + "?version=2", headers=users["shelter"]).is_success
    cid = publish(users)
    assert (
        client.patch(
            f"/v1/shelter/campaigns/{cid}/draft", headers=users["shelter"], json=body
        ).status_code
        == 409
    )
    assert (
        "evidence"
        not in client.get(f"/v1/campaigns/{cid}", headers=users["donor"]).json()
    )


def test_reversal():
    users = room()
    cid = publish(users, 3000)
    sponsor(users, 5000)
    iid = start(users, cid, 2000).json()["id"]
    url = f"/v1/contributions/{iid}/refund"

    def reverse(_):
        return client.post(url, headers=users["donor"]).json()["status"]

    assert client.post(url, headers=users["donor"]).status_code == 409
    assert confirm(users, iid)["matched"] == 1000
    assert client.post(url, headers=room()["donor"]).status_code == 404
    with ThreadPoolExecutor(3) as pool:
        assert list(pool.map(reverse, range(3))) == ["refunded"] * 3
    assert confirm(users, iid)["status"] == "refunded"
    assert (
        client.get("/v1/sponsor/funds", headers=users["sponsor"]).json()["available"]
        == 5000
    )
    assert client.get("/v1/campaigns", headers=users["donor"]).json()[0]["raised"] == 0
    with connect() as conn:
        assert conn.execute(
            "select count(*) n,sum(abs(sen)) gross,sum(sen) net from journal where intent=%s",
            (iid,),
        ).fetchone() == {"n": 6, "gross": 12000, "net": 0}
        assert conn.execute(
            "select direct,matched from postings where intent=%s", (iid,)
        ).fetchone() == {"direct": 2000, "matched": 1000}
        with conn.transaction(force_rollback=True):
            conn.execute("update campaigns set raised=1 where id=%s", (cid,))
            assert (
                conn.execute(
                    "select issue from discrepancies where id=%s", (cid,)
                ).fetchone()["issue"]
                == "campaign"
            )
    assert (
        client.post("/v1/review/reconciliation/run", headers=users["reviewer"]).json()
        == []
    )


def test_decline_and_late_confirm():
    users = room()
    iid = start(users, publish(users), 2000).json()["id"]
    url = f"/v1/contributions/{iid}/decline"
    for _ in range(2):
        assert client.post(url, headers=users["donor"]).json()["status"] == "failed"
    assert confirm(users, iid)["status"] == "conflict"
    assert client.get("/v1/work", headers=users["shelter"]).json()[0]["raised"] == 0
    assert client.post(
        "/v1/review/reconciliation/run", headers=users["reviewer"]
    ).json() == [{"issue": "payload conflict", "id": iid}]


def test_moderation():
    users = room()
    cid = publish(users)
    url = f"/v1/campaigns/{cid}/messages"

    def message(role, kind):
        return client.post(
            url, headers=users[role], json={"kind": kind, "body": "Example message"}
        )

    def decide(mid, decision, reviewer=users["reviewer"]):
        return client.post(
            f"/v1/review/messages/{mid}",
            headers=reviewer,
            json={"decision": decision, "reason": "Examples reviewed"},
        )

    def browse():
        return client.get("/v1/campaigns", headers=users["donor"]).json()

    assert message("donor", "update").status_code == 403
    mid = message("shelter", "update").json()["id"]
    assert not browse()[0]["updates"]
    assert decide(mid, "publish", room()["reviewer"]).status_code == 404
    assert decide(mid, "publish").is_success
    assert decide(mid, "dismiss").status_code == 409
    assert browse()[0]["updates"][0]["text"] == "Example message"
    iid = start(users, cid, 100).json()["id"]
    report = message("donor", "report").json()["id"]
    assert decide(report, "publish").status_code == 422
    assert decide(report, "pause").is_success
    assert not browse()
    assert confirm(users, iid)["status"] == "review"
    assert start(users, cid, 100).status_code == 409
    assert decide(message("donor", "report").json()["id"], "resume").is_success
    assert browse()
    for role in users:
        assert client.get("/v1/dashboard", headers=users[role]).is_success
    assert client.get("/v1/dashboard", headers=room()["donor"]).json() == []
    assert client.post(
        "/v1/sponsor/preview",
        headers=users["sponsor"],
        json={"budget": 1000, "cap": 500},
    ).json() == {
        "estimate": 500,
        "arrival": [500, 500] + [0] * 8,
        "balanced": [100] * 10,
    }
    assert client.get("/v1/sponsor/funds", headers=users["sponsor"]).json() is None


def test_quota():
    from apps.api.limits import Quota

    t = [0]
    limited = TestClient(Quota(app, limit=1, clock=lambda: t[0]))
    assert limited.post("/v1/demo").is_success
    assert limited.post("/v1/demo").status_code == 429
    t[0] = 60
    assert limited.post("/v1/demo", content="a" * 17000).status_code == 413
