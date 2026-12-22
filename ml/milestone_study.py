"""Seeded synthetic planning benchmark. Run python -m ml.milestone_study."""

import json
from random import Random
from statistics import mean
from time import perf_counter_ns

from apps.api.milestones import Need, plan


def run():
    rng = Random(810)
    report = {}
    for n in [10, 50, 100]:
        data = {}
        for _ in range(100):
            rows = [
                Need(
                    rng.choice([50, 100, 110, 250, 500, 1000, 1500, 3000, 4500]),
                    rng.choice([500, 1000, 5000]),
                    rng.randint(1, 5),
                    rng.choice([50, 100, 110, 500]),
                    rng.random() < 0.7,
                    rng.random() < 0.9,
                    rng.randrange(31),
                )
                for _ in range(n)
            ]
            rows.sort(key=lambda x: -x.wait)
            for name in ["A1", "A2", "A3", "A4", "A5"]:
                start = perf_counter_ns()
                g = plan(rows, 5000, name)
                ms = (perf_counter_ns() - start) / 1e6
                perturbed = plan(rows, 5100, name)
                assert sum(g) <= 5000 and all(
                    not a or r.floor <= a <= r.ceiling for a, r in zip(g, rows)
                )
                done = [r for r, a in zip(rows, g) if a == r.gap]
                sample = {
                    "completed": len(done),
                    "weighted": sum(r.weight for r in done),
                    "gap_fraction": sum(g)
                    / max(1, sum(r.gap for r in rows if r.eligible)),
                    "utilization": sum(g) / 5000,
                    "hhi": sum(a * a for a in g) / max(1, sum(g) ** 2),
                    "unserved_wait_days": sum(
                        r.wait for r, a in zip(rows, g) if r.eligible and not a
                    ),
                    "changed_fraction": mean(a != b for a, b in zip(g, perturbed)),
                    "ms": ms,
                }
                for t in [50, 100, 101, 110, 200, 500, 1000]:
                    sample[f"at_least_{t}"] = sum(a >= t for a in g)
                data.setdefault(name, []).append(sample)
        report[n] = {
            k: {metric: round(mean(r[metric] for r in v), 5) for metric in v[0]}
            for k, v in data.items()
        }
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
