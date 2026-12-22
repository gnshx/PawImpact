"""Integer batch planning. One current milestone per distinct campaign."""

from dataclasses import dataclass

from .policy import LIMIT, waterfill


@dataclass(frozen=True)
class Need:
    gap: int
    cap: int
    weight: int = 1
    minimum: int = 1
    partial: bool = True
    eligible: bool = True
    wait: int = 0

    def __post_init__(self):
        for n, low, high in [
            (self.gap, 1, LIMIT),
            (self.cap, 0, LIMIT),
            (self.weight, 1, 5),
            (self.minimum, 1, LIMIT),
            (self.wait, 0, LIMIT),
        ]:
            if type(n) != int or not low <= n <= high:
                raise ValueError("Invalid milestone")
        if type(self.partial) != bool or type(self.eligible) != bool:
            raise ValueError("Invalid rule")

    @property
    def floor(self):
        return min(self.minimum, self.gap) if self.partial else self.gap

    @property
    def ceiling(self):
        value = min(self.gap, self.cap)
        return value if self.eligible and value >= self.floor else 0


def exact(rows, budget, weighted):
    # Minimum cost for each attainable completion score, bit mask for traceback.
    states = {0: (0, 0)}
    for i, r in enumerate(rows):
        if r.ceiling < r.gap:
            continue
        for score, (cost, mask) in list(states.items()):
            new = score + (r.weight if weighted else 1)
            candidate = cost + r.gap
            if candidate <= budget and candidate < states.get(new, (budget + 1,))[0]:
                states[new] = (candidate, mask | (1 << i))
    mask = states[max(states)][1]
    return [r.gap if mask >> i & 1 else 0 for i, r in enumerate(rows)]


def plan(rows, budget, policy):
    if type(budget) != int or not 0 <= budget <= LIMIT or len(rows) > 200:
        raise ValueError("Invalid batch")
    if policy in ("A3", "A4"):
        return exact(rows, budget, policy == "A4")
    if policy == "A2":
        caps = [r.ceiling for r in rows]
        while True:
            gifts = waterfill(caps, budget)
            invalid = [i for i, x in enumerate(gifts) if 0 < x < rows[i].floor]
            if not invalid:
                return gifts
            # Drop one largest unmet floor, then refill. A constrained heuristic.
            caps[max(invalid, key=lambda i: (rows[i].floor, i))] = 0
    if policy not in ("A1", "A5"):
        raise ValueError("Unknown policy")
    gifts = []
    typical = 0
    for r in rows:
        cap = r.ceiling
        # Online reserve for one typical future request. No access to future rows.
        reserve = min(budget // 2, typical) if policy == "A5" and r.weight < 4 else 0
        grant = min(cap, budget - reserve)
        if grant < r.floor:
            grant = 0
        gifts.append(grant)
        budget -= grant
        if cap:
            typical = (typical * 3 + cap) // 4 if typical else cap
    return gifts


def reviewed(rows, terms):
    requests = []
    for row in rows:
        if terms.category not in ("All", row["category"]):
            continue
        # Apply hypothetical direct gift first, then find next incomplete line.
        if row["goal"] - row["raised"] <= 2000:
            continue
        balance = row["raised"] + 2000
        for item in row["milestones"]:
            balance -= item["amount"]
            if balance < 0:
                ceiling = min(
                    2000 * terms.ratio // 10000,
                    terms.cap,
                    terms.campaign_cap or terms.cap,
                )
                requests.append(
                    Need(
                        -balance,
                        ceiling,
                        item.get("weight", 1),
                        item.get("minimum", 1),
                        item.get("partial", True),
                    )
                )
                break
    if len(requests) > 200:
        raise ValueError("Limit preview to 200 cases")
    result = []
    for policy in ("A1", "A2", "A3", "A4", "A5"):
        grants = plan(requests, terms.budget, policy)
        done = [r for r, g in zip(requests, grants) if g == r.gap]
        result.append(
            {
                "policy": policy,
                "spent": sum(grants),
                "completed": len(done),
                "weight": sum(r.weight for r in done),
            }
        )
    return {"cases": len(requests), "plans": result}
