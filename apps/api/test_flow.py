import json
from pathlib import Path

from fastapi.testclient import TestClient

from apps.api.main import app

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
