from itertools import product
from random import Random

import pytest

from apps.api.funding import Fund
from apps.api.milestones import Need, plan, reviewed


def test_oracle():
    rng = Random(712)
    for _ in range(200):
        rows = [
            Need(
                rng.randint(1, 20),
                rng.randint(0, 20),
                rng.randint(1, 5),
                rng.randint(1, 6),
                bool(rng.randrange(2)),
                bool(rng.randrange(2)),
            )
            for _ in range(7)
        ]
        b = rng.randrange(40)
        for name in ("A1", "A2", "A3", "A4", "A5"):
            g = plan(rows, b, name)
            assert sum(g) <= b and all(
                x == 0 or r.floor <= x <= r.ceiling for x, r in zip(g, rows)
            )
            if name in ("A3", "A4"):
                w = [r.weight if name == "A4" else 1 for r in rows]
                optimum = max(
                    sum(v * z for v, z in zip(w, m))
                    for m in product([0, 1], repeat=len(rows))
                    if sum(v * r.gap for v, r in zip(m, rows)) <= b
                    and all(not v or r.ceiling == r.gap for v, r in zip(m, rows))
                )
                assert sum(z for z, x, r in zip(w, g, rows) if x == r.gap) == optimum
        assert plan(rows, b, "A5")[:4] == plan(rows[:4], b, "A5")


def test_preview():
    row = {
        "category": "Food",
        "raised": 0,
        "goal": 3500,
        "milestones": [
            {"amount": 2000},
            {"amount": 1500, "weight": 4, "partial": False},
        ],
    }
    assert reviewed([row], Fund(budget=5000, cap=1000))["plans"][0]["spent"] == 0
    assert reviewed([row], Fund(budget=5000, cap=2000))["plans"][3]["weight"] == 4
    assert not reviewed([row], Fund(budget=5000, cap=2000, category="Shelter"))["cases"]
    with pytest.raises(ValueError):
        plan([], True, "A1")


def test_lab():
    from apps.api.lab import Scenario, compare
    from apps.api.test_flow import client, room

    s = Scenario(
        count=5,
        budget=5000,
        cap=5000,
        minimum=1,
        partial=True,
        arrivals=20,
        items=[
            {"cost": x, "weight": w}
            for x, w in zip([1500, 3000, 1000, 4500, 2000], [2, 3, 1, 5, 2])
        ],
    )
    result = compare(s)
    assert result == compare(s)
    for i, row in enumerate(result["results"]):
        assert row["wins"] + row["losses"] <= result["trials"]
        assert row["delta"] == pytest.approx(
            row["complete"] - result["results"][0]["complete"]
        )
        assert row["unspent"] == pytest.approx(s.budget * (1 - row["utilization"]))
        assert sum(r["awards"][i] for r in result["example"]) <= s.budget
        assert all(
            0 <= r["awards"][i] <= min(r["cost"], s.cap) for r in result["example"]
        )
    assert result["results"][2]["losses"] == 0
    assert result["results"][2]["complete"] == 3
    assert all(0 <= x["utilization"] <= 1 for x in result["results"])
    u = room()
    for role, code in [("donor", 403), ("sponsor", 200)]:
        assert (
            client.post(
                "/v1/sponsor/lab", headers=u[role], json=s.model_dump()
            ).status_code
            == code
        )
    s.cap = 100
    limited = compare(s)["results"][2]
    assert limited["unspent"] == s.budget and limited["unfunded"] == 5
    s.arrivals = 0
    assert compare(s)["example"] == []
    assert all(x["complete"] == x["utilization"] == 0 for x in compare(s)["results"])
