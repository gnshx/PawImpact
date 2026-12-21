"""Synthetic batch comparison. Each request concerns a distinct campaign."""

from random import Random
from statistics import mean
from time import perf_counter_ns

from apps.api.policy import award, rank


def scenarios(seed):
    rng = Random(seed)
    for query in range(100):
        pool = [
            {
                "id": f"{seed}-{query}-{i}",
                "goal": 10000,
                "raised": rng.randrange(10000),
                "age_days": rng.randrange(60),
                "species": rng.choice(["Dog", "Cat"]),
            }
            for i in range(25)
        ]
        yield rng.choice(["Dog", "Cat"]), pool


def comparisons():
    strategies = {
        "B0": lambda row, p: (row["age_days"], row["id"]),
        "B1": lambda row, p: (row["raised"], row["id"]),
        "B2": rank,
    }
    seen = set()
    for split, seed in [("development", 31), ("holdout", 47)]:
        results = {name: [] for name in strategies}
        for pref, pool in scenarios(seed):
            ids = {r["id"] for r in pool}
            assert len(ids) == 25 and ids.isdisjoint(seen)
            seen.update(ids)
            for name, score in strategies.items():
                top = sorted(pool, key=lambda row: score(row, pref))[:5]
                results[name].append(
                    (
                        mean(r["species"] == pref for r in top),
                        mean(1 - r["raised"] / r["goal"] for r in top),
                        mean(r["age_days"] for r in top),
                    )
                )
        for name, values in results.items():
            print(
                split,
                name,
                "preference share, gap share, age days",
                *[round(mean(column), 4) for column in zip(*values)],
            )


def experiment():
    comparisons()
    rng = Random(21)
    results = {k: [] for k in ["none", "arrival", "largest gap"]}
    for _ in range(200):
        cases = [(rng.randint(1, 5000), rng.randint(0, 10000)) for _ in range(50)]
        for name, rows in zip(
            results, [cases, cases, sorted(cases, key=lambda r: -r[1])]
        ):
            budget = 15000
            grants = []
            for amount, gap in rows:
                m = 0 if name == "none" else award(amount, gap, budget, 1000)
                assert 0 <= m <= min(gap, amount, 1000, budget)
                grants.append(m)
                budget -= m
            assert sum(grants) + budget == 15000
            results[name].append(
                (
                    sum(grants),
                    sum(m > 0 for m in grants),
                    sum(m * g for m, (_, g) in zip(grants, rows)) / max(1, sum(grants)),
                )
            )
    for k, v in results.items():
        print(
            k,
            "mean allocated sen, campaigns matched, grant-weighted gap sen",
            *[round(mean(col), 2) for col in zip(*v)],
        )
    rows = [
        {
            "id": i,
            "goal": 10000,
            "raised": rng.randrange(10000),
            "age_days": i,
            "species": "Cat" if i % 2 else "Dog",
        }
        for i in range(100)
    ]
    times = []
    for _ in range(1000):
        start = perf_counter_ns()
        sorted(rows, key=lambda r: rank(r, "Dog"))
        times.append((perf_counter_ns() - start) / 1e6)
    print("100 synthetic rows, 1000 sorts, p95 ms", sorted(times)[949])


if __name__ == "__main__":
    experiment()
