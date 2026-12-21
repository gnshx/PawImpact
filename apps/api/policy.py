"""B2-v1. MYR sen only, up to RM 1 million per input."""

LIMIT = 100_000_000


def award(amount, gap_after, available, cap, active=True):
    if any(
        type(x) is not int or not 0 <= x <= LIMIT
        for x in (amount, gap_after, available, cap)
    ):
        raise ValueError("Invalid sen")
    return min(amount, gap_after, available, cap) if active else 0


def rank(row, preference=None):
    matches = preference in ("Dog", "Cat") and preference == row.get("species")
    gap = 1 - row["raised"] / row["goal"]
    fresh = max(0, 1 - max(0, row.get("age_days", 30)) / 30)
    return (-(0.5 * matches + 0.4 * gap + 0.1 * fresh), str(row["id"]))


def waterfill(caps, budget):
    """Integer max-min allocation, batch preview only."""
    if any(type(x) is not int or not 0 <= x <= LIMIT for x in [budget, *caps]):
        raise ValueError("Invalid sen")
    grants = [0] * len(caps)
    for remaining, index in zip(
        range(len(caps), 0, -1), sorted(range(len(caps)), key=caps.__getitem__)
    ):
        grants[index] = min(caps[index], budget // remaining)
        budget -= grants[index]
    # Integer division may give larger shares to later rows. Reassign the
    # last one-sen increments in input order among equally eligible peers.
    high = max(grants, default=0)
    if high:
        boundary = [i for i, cap in enumerate(caps) if cap >= high]
        extras = sum(grants[i] == high for i in boundary)
        for pos, i in enumerate(boundary):
            grants[i] = high if pos < extras else high - 1
    return grants


def diversify(ordered):
    rows = list(ordered)
    if len(rows) > 5 and len({r.get("species") for r in rows[:5]}) == 1:
        primary = rows[0].get("species")
        for i, row in enumerate(rows[5:], 5):
            if {primary, row.get("species")} == {"Cat", "Dog"}:
                rows.insert(4, rows.pop(i))
                break
    return rows
