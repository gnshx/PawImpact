"""Shared deterministic simulator. No reads from payment or campaign tables."""

from random import Random
from statistics import mean

from fastapi import APIRouter
from pydantic import Field

from .main import Actor, Input, Sen, require
from .milestones import Need, plan

router = APIRouter(prefix="/v1")
POLICIES = ("A1", "A2", "A3", "A4", "A5")


class Item(Input):
    cost: Sen
    weight: int = Field(ge=1, le=5, strict=True)


class Scenario(Input):
    budget: Sen
    cap: Sen
    minimum: Sen
    partial: bool = Field(strict=True)
    count: int = Field(ge=1, le=50, strict=True)
    arrivals: float = Field(ge=0, le=20, allow_inf_nan=False)
    items: list[Item] = Field(min_length=1, max_length=10)


def compare(data, seed=716, trials=40):
    rng = Random(seed)
    totals = {p: [] for p in POLICIES}
    demand = []
    example = None
    for _ in range(trials):
        # One qualifying arrival per case at most. Independent exponential clocks.
        arrivals = (
            sorted((rng.expovariate(data.arrivals), i) for i in range(data.count))
            if data.arrivals
            else []
        )
        cases = [data.items[i % len(data.items)] for t, i in arrivals if t <= 1]
        rows = [
            Need(c.cost, data.cap, c.weight, data.minimum, data.partial) for c in cases
        ]
        demand.append(len(rows))
        grants_by_policy = {}
        for policy in POLICIES:
            grants = plan(rows, data.budget, policy)
            done = [c for c, g in zip(rows, grants) if g == c.gap]
            grants_by_policy[policy] = grants
            totals[policy].append(
                (len(done), sum(c.weight for c in done), sum(grants), grants.count(0))
            )
        if example is None:
            example = [
                {
                    "cost": case.gap,
                    "weight": case.weight,
                    "awards": [grants_by_policy[p][i] for p in POLICIES],
                }
                for i, case in enumerate(rows)
            ]
    results = []
    for p, samples in totals.items():
        complete, weight, spent, untouched = map(mean, zip(*samples))
        differences = [
            row[0] - base[0] for row, base in zip(samples, totals["A1"], strict=True)
        ]
        results.append(
            {
                "policy": p,
                "unfunded": untouched,
                "unspent": data.budget - spent,
                "delta": mean(differences),
                "wins": sum(d > 0 for d in differences),
                "losses": sum(d < 0 for d in differences),
                "complete": complete,
                "weight": weight,
                "utilization": spent / data.budget,
            }
        )
    return {
        "example": example,
        "seed": seed,
        "trials": trials,
        "mean_arrivals": mean(demand),
        "results": results,
    }


@router.post("/sponsor/lab")
def simulate(data: Scenario, user: Actor):
    require(user, "sponsor")
    return compare(data)
