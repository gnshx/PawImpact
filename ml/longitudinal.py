"""Paired rolling synthetic demand and overlapping sponsor pools."""

import json
from dataclasses import replace
from random import Random
from statistics import mean

from apps.api.milestones import Need, plan


def trial(seed, policy, split):
    rng = Random(seed)
    original = [rng.randrange(10, 91) * 50 for _ in range(36)]
    remaining = original.copy()
    deadlines = [rng.randrange(2, 15) for _ in original]
    weights = [rng.randrange(1, 6) for _ in original]
    received = [0] * len(original)
    gaps = 0
    for day in range(1, 15):
        # Generate every random draw independently of prior allocations.
        draws = [(rng.random(), rng.random(), rng.random()) for _ in original]
        for i, (_, change, _) in enumerate(draws):
            if change < 0.08 and day <= deadlines[i] and remaining[i]:
                remaining[i] += 250
        active = sorted(
            (
                i
                for i, (x, _, _) in enumerate(draws)
                if x < (0.3 if day <= 7 else 0.6)
                and day <= deadlines[i]
                and remaining[i]
            ),
            key=lambda i: draws[i][2],
        )
        caps = {i: 1000 for i in active}
        for fund, amount in enumerate([1500, 1500] if split else [3000]):
            # A second sponsor accepts only even IDs. Both draw on the same gap and cap.
            ids = [i for i in active if remaining[i] and (not fund or i % 2 == 0)]
            rows = [Need(remaining[i], caps[i], weights[i], 100, True) for i in ids]
            method = policy
            if policy == "deadline":
                method = "A4"
                rows = [
                    replace(row, weight=min(5, row.weight + 2))
                    if deadlines[i] == day
                    else row
                    for row, i in zip(rows, ids)
                ]
            grants = plan(rows, amount, method)
            assert sum(grants) <= amount
            for i, g in zip(ids, grants):
                caps[i] -= g
                remaining[i] -= g
                received[i] += g
                assert min(caps[i], remaining[i]) >= 0
        gaps += sum(bool(r) and day <= d for d, r in zip(deadlines, remaining))
    return {
        "closed": remaining.count(0),
        "utilization": sum(received) / 42000,
        "never_supported": received.count(0),
        "open_case_days": gaps,
        "jain": sum(received) ** 2
        / max(1, len(received) * sum(x * x for x in received)),
    }


def report():
    data = {}
    for split in [False, True]:
        results = {}
        for policy in ["A1", "A2", "A3", "A4", "A5", "deadline"]:
            trials = [trial(seed, policy, split) for seed in range(900, 1000)]
            results[policy] = {
                key: round(mean(t[key] for t in trials), 4) for key in trials[0]
            }
        data["restricted_split" if split else "single"] = results
    return data


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
