from random import Random
from statistics import mean
from time import process_time

from apps.api.policy import award, diversify, rank, waterfill
from ml.experiment import scenarios


def validate():
    rng = Random(212)
    for budget in [0, 5000, 60000]:
        delta = []
        stats = [[], []]
        for _ in range(100):
            caps = [
                award(rng.randint(1, 5000), rng.randint(0, 10000), budget, 1000)
                for _ in range(50)
            ]
            first = []
            left = budget
            for cap in caps:
                first.append(min(left, cap))
                left -= first[-1]
            for series, grants in zip(
                stats, [first, waterfill(caps, budget)], strict=True
            ):
                assert all(0 <= g <= c for g, c in zip(grants, caps, strict=True))
                assert sum(grants) == min(budget, sum(caps))
                count = sum(g > 0 for g in grants)
                series.append(
                    [
                        sum(grants),
                        sum(g >= 100 for g in grants),
                        sum(grants) / max(1, count),
                        sum(g * g for g in grants) / max(1, sum(grants) ** 2),
                    ]
                )
            delta.append(stats[1][-1][1] - stats[0][-1][1])
        for name, data in zip(["arrival", "max-min"], stats, strict=True):
            print(
                budget,
                name,
                "spent, covered >=100 sen, size per recipient, HHI",
                *[round(mean(col), 4) for col in zip(*data)],
            )
        boot = Random(420)
        draws = sorted(mean(boot.choices(delta, k=len(delta))) for _ in range(2000))
        print(
            "paired coverage delta, 95% interval", mean(delta), draws[49], draws[1949]
        )
    pools = list(scenarios(71))
    for policy in [list, diversify]:
        observations = []
        for pref, pool in pools:
            top = policy(sorted(pool, key=lambda r: rank(r, pref)))[:5]
            observations.append(
                (
                    len({r["species"] for r in top}) == 2,
                    mean(r["species"] == pref for r in top),
                )
            )
        print(
            policy.__name__,
            "both species, preference share",
            *[mean(m) for m in zip(*observations)],
        )
    start = process_time()
    for _ in range(60):
        for pref, pool in pools:
            sorted(pool, key=lambda r: rank(r, pref))
    print("6000 B2 sorts x 25 CPU seconds", round(process_time() - start, 4))


if __name__ == "__main__":
    validate()
