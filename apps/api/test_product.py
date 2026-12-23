from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from apps.api.test_flow import client, confirm, draft, publish, room, start


def test_guest_scope_replay_and_revocation():
    u = room()
    one = publish(u)
    two = publish(u)
    url = f"/v1/shelter/campaigns/{one}"
    link = client.post(url + "/share", headers=u["shelter"]).json()["id"]

    def guest():
        token = client.post("/v1/shared/" + link).json()["token"]
        return {"donor": {"Authorization": "Bearer " + token}}

    a, b = guest(), guest()
    assert client.get("/v1/work", headers=a["donor"]).status_code == 403
    assert client.get("/v1/campaigns/" + two, headers=a["donor"]).status_code == 404
    assert start(a, two, 300).status_code == 404
    rows = client.get("/v1/campaigns", headers=a["donor"]).json()
    assert len(rows) == 1 and "evidence" not in rows[0] and "room" not in rows[0]
    key = str(uuid4())
    iid = start(a, one, 100, key).json()["id"]
    assert start(b, one, 100, key).json()["id"] != iid
    assert confirm(a, iid)["status"] == "confirmed"
    for other in (u, b):
        path = "/v1/contributions/" + iid
        for action in ["simulate", "refund", "decline"]:
            assert (
                client.post(path + "/" + action, headers=other["donor"]).status_code
                == 404
            )
        assert client.get(path, headers=other["donor"]).status_code == 404
        assert all(
            r["id"] != iid
            for r in client.get("/v1/dashboard", headers=other["donor"]).json()
        )
    assert client.post(url + "/revoke", headers=u["shelter"]).is_success
    assert client.post("/v1/shared/" + link).status_code == 404
    assert client.get("/v1/campaigns", headers=a["donor"]).status_code == 401


def test_rules_under_contention():
    u = room()
    cid = publish(u)
    policy = {
        "budget": 5000,
        "cap": 1000,
        "campaign_cap": 750,
        "ratio": 5000,
        "category": "General",
        "hours": 2,
    }
    assert client.post(
        "/v1/sponsor/funds", headers=u["sponsor"], json=policy
    ).is_success
    pending = [start(u, cid, 1001).json() for _ in range(2)]
    assert [x["estimate"] for x in pending] == [500, 500]
    with ThreadPoolExecutor(2) as pool:
        receipts = list(pool.map(lambda r: confirm(u, r["id"]), pending))
    assert sorted(r["matched"] for r in receipts) == [250, 500]
    assert start(u, cid, 100).json()["estimate"] == 0
    assert client.post(
        "/v1/contributions/" + receipts[0]["id"] + "/refund", headers=u["donor"]
    ).is_success
    assert start(u, cid, 1000).json()["estimate"] == receipts[0]["matched"]
    other = room()
    second = publish(other)
    policy["category"] = "Food"
    client.post(
        "/v1/sponsor/funds", headers=other["sponsor"], json=policy
    ).raise_for_status()
    assert start(other, second, 1000).json()["estimate"] == 0


def test_itemized_revision():
    u = room()
    case = {**draft, "milestones": [{"label": "Checkup", "amount": 4000}]}
    path = "/v1/shelter/campaigns"
    assert client.post(path, headers=u["shelter"], json=case).status_code == 422
    case["milestones"].append({"label": "Care", "amount": 6000})
    cid = client.post(path, headers=u["shelter"], json=case).json()["id"]
    client.post(f"{path}/{cid}/submit", headers=u["shelter"]).raise_for_status()
    client.post(
        f"/v1/review/revisions/{cid}/decision",
        headers=u["reviewer"],
        json={"decision": "rejected", "reason": "Add details"},
    ).raise_for_status()
    assert client.post(f"{path}/{cid}/revise", headers=u["shelter"]).is_success
    assert client.post(f"{path}/{cid}/revise", headers=u["shelter"]).status_code == 409
    rows = client.get("/v1/work", headers=u["shelter"]).json()
    assert rows[0]["parent_id"] == cid and rows[0]["milestones"] == case["milestones"]
    assert rows[1]["status"] == "rejected" and rows[1]["reason"] == "Add details"


def test_photo():
    from io import BytesIO

    from PIL import Image

    u = room()
    cid = client.post("/v1/shelter/campaigns", headers=u["shelter"], json=draft).json()[
        "id"
    ]
    url = f"/v1/assets/photos/{cid}"
    headers = {
        **u["shelter"],
        "content-type": "image/png",
        "X-Alt-Text": "Fictional%20cat",
    }

    def put(data, consent=True):
        return client.put(
            url + f"?version=1&consent={consent}", headers=headers, content=data
        )

    assert put(b"bad").status_code == 422
    disguised = BytesIO()
    Image.new("RGB", (32, 32)).save(disguised, format="TIFF")
    assert put(disguised.getvalue()).status_code == 422
    data = BytesIO()
    Image.new("RGB", (64, 64)).save(data, format="PNG")
    assert put(data.getvalue(), False).status_code == 422
    result = put(data.getvalue())
    result.raise_for_status()
    assert "dark" in " ".join(result.json()["suggestions"])
    assert client.get(url, headers=u["donor"]).status_code == 404
    assert client.get(url, headers=u["reviewer"]).status_code == 404
    client.post(
        f"/v1/shelter/campaigns/{cid}/submit", headers=u["shelter"]
    ).raise_for_status()
    assert client.get(url, headers=u["reviewer"]).is_success
    assert put(data.getvalue()).status_code == 409
    client.post(
        f"/v1/review/revisions/{cid}/decision",
        headers=u["reviewer"],
        json={"decision": "published", "reason": "Verified sample"},
    ).raise_for_status()
    assert client.get(url, headers=u["donor"]).content.startswith(b"\xff\xd8")
    assert client.get(url, headers=room()["donor"]).status_code == 404
    assert (
        client.get("/v1/campaigns", headers=u["donor"]).json()[0]["photo_alt"]
        == "Fictional cat"
    )


def test_return_and_worker():
    from apps.api.main import connect
    from apps.api.worker import tick

    u = room()
    cid = publish(u, 500)
    a, b = [start(u, cid, 400).json()["id"] for _ in range(2)]
    assert confirm(u, a)["status"] == "confirmed"
    assert confirm(u, b)["status"] == "review"

    def resolve(who, iid):
        return client.post(
            "/v1/review/returns/" + iid, headers=who, json={"reason": "Late event"}
        )

    assert resolve(u["shelter"], b).status_code == 403
    assert resolve(room()["reviewer"], b).status_code == 404
    assert resolve(u["reviewer"], a).status_code == 404
    assert resolve(u["reviewer"], b).is_success
    assert resolve(u["reviewer"], b).status_code == 404
    assert confirm(u, b)["returned_at"]
    assert (
        client.post("/v1/review/reconciliation/run", headers=u["reviewer"]).json() == []
    )
    with connect() as conn:
        while tick(conn):
            pass
        assert tick(conn) == 0
        assert conn.execute("select count(*) n from daily_checks").fetchone()["n"] >= 1
    history = client.get("/v1/review/audit", headers=u["reviewer"]).json()
    assert sorted(x["action"] for x in history if x["id"] == b) == [
        "returned",
        "review",
    ]
    assert client.get("/v1/review/audit", headers=u["donor"]).status_code == 403
    assert not client.get("/v1/review/audit", headers=room()["reviewer"]).json()


def test_widget():
    u = room()
    cid = publish(u)
    path = "/v1/shelter/campaigns/" + cid
    link = client.post(path + "/share", headers=u["shelter"]).json()["id"]
    endpoint = "/v1/widget/" + link
    response = client.get(endpoint)
    assert response.headers["cache-control"] == "no-store"
    assert set(response.json()) == {
        "animal",
        "goal",
        "raised",
        "status",
        "deadline",
        "ratio",
    }
    client.post(path + "/revoke", headers=u["shelter"]).raise_for_status()
    assert client.get(endpoint).status_code == 404


def test_insights():
    u = room()
    cid = publish(u)
    path = "/v1/insights"
    assert client.get(path, headers=u["donor"]).status_code == 403
    assert client.get(path, headers=room()["shelter"]).json() == []
    client.post(
        "/v1/sponsor/funds", headers=u["sponsor"], json={"budget": 5000, "cap": 1000}
    ).raise_for_status()
    a = start(u, cid, 2000).json()["id"]
    confirm(u, a)
    confirm(u, a)
    row = client.get(path, headers=u["sponsor"]).json()[0]
    assert (row["weekly"], row["matched_gifts"], row["sponsor_weekly"]) == (
        3000,
        1,
        1000,
    )
    assert "evidence" not in row
    link = client.post(
        f"/v1/shelter/campaigns/{cid}/share", headers=u["shelter"]
    ).json()["id"]
    cards = client.post("/v1/community", json=[link, link]).json()
    assert len(cards) == 1 and cards[0]["matched"] and cards[0]["raised"] == 3000
    client.post(
        "/v1/contributions/" + a + "/refund", headers=u["donor"]
    ).raise_for_status()
    row = client.get(path, headers=u["shelter"]).json()[0]
    assert row["weekly"] == row["matched_gifts"] == row["sponsor_weekly"] == 0
    assert not client.post("/v1/community", json=[link]).json()[0]["matched"]
    client.post(
        f"/v1/shelter/campaigns/{cid}/revoke", headers=u["shelter"]
    ).raise_for_status()
    assert client.post("/v1/community", json=[link]).json() == []


def test_follow_updates():
    users = room()
    cid = publish(users)
    path = f"/v1/following/{cid}/"
    donor = users["donor"]
    assert client.post(path + "follow", headers=room()["donor"]).status_code == 404
    assert client.get("/v1/following", headers=users["sponsor"]).status_code == 403
    assert not client.post(path + "follow", headers=donor).json()[0]["unread"]
    mid = client.post(
        f"/v1/campaigns/{cid}/messages",
        headers=users["shelter"],
        json={"kind": "update", "body": "Meals delivered"},
    ).json()["id"]
    assert client.get("/v1/following", headers=donor).json()[0]["latest"] is None
    client.post(
        f"/v1/review/messages/{mid}",
        headers=users["reviewer"],
        json={"decision": "publish", "reason": "Example checked"},
    ).raise_for_status()
    row = client.post(path + "follow", headers=donor).json()[0]
    assert row["unread"] and row["latest"]["text"] == "Meals delivered"
    assert not client.post(path + "read", headers=donor).json()[0]["unread"]
    assert client.post(path + "unfollow", headers=donor).json() == []


def test_copilot_scope():
    u = room()
    cid = publish(u)
    path = f"/v1/shelter/campaigns/{cid}/sources"
    topic = {"query": draft["purpose"]}
    assert client.post(path, headers=u["donor"], json=topic).status_code == 403
    assert client.post(path, headers=room()["shelter"], json=topic).status_code == 404
    assert (
        client.post(path, headers=u["shelter"], json=topic).json()[0]["text"]
        == draft["purpose"]
    )
    for query in ("unverified diagnosis", draft["evidence"][:120], "the and"):
        assert (
            client.post(path, headers=u["shelter"], json={"query": query}).json() == []
        )


def test_semantic_fallback():
    import pytest

    from apps.api.insights import retrieve
    from apps.api.semantic import ROOT

    if not (ROOT / "model.safetensors").exists():
        pytest.skip("Run scripts/prepare_semantic.py for embedding tests")
    records = [{"text": "Recovery food"}, {"text": "Transport booked"}]
    assert retrieve("recovery meals", records) == [
        {"text": "Recovery food", "related": ["meals", "food"]}
    ]
    assert retrieve("transportation", records)[0]["text"] == "Transport booked"
    assert retrieve("meals", [*records, {"text": "meals"}]) == [{"text": "meals"}]
    for query in ("diagnosis", "surgery", "not food", "food 500", "meals medication"):
        assert retrieve(query, records) == []


def test_focus_guardrails():
    from PIL import Image, ImageFilter

    from apps.api.focus import likely_blur

    pattern = Image.new("L", (256, 192))
    pattern.putdata(
        [255 * ((x // 12 + y // 12) % 2) for y in range(192) for x in range(256)]
    )
    assert not likely_blur(pattern)
    assert likely_blur(pattern.filter(ImageFilter.GaussianBlur(3)))
    assert not likely_blur(Image.new("L", (128, 128), 128))
    assert not likely_blur(pattern.resize((64, 64)))
