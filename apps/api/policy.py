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
