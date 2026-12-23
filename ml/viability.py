"""Monthly sponsor sensitivity in MYR sen. No behavioral inference."""


def monthly(donors, gift=2000, budget=25000, cap=1000, bps=300, fixed=0, hosting=5000):
    direct = donors * gift
    matched = min(budget, donors * min(cap, gift))
    processing = donors * ((gift * bps + 5000) // 10000 + fixed)
    return direct + matched - processing - hosting


def sensitivity():
    # Stress reducing the donor count relative to 50 gifts without matching.
    reference = monthly(50, budget=0)
    threshold = next(n for n in range(1001) if monthly(n) >= reference)
    assert monthly(50) == 117000 and reference == 92000
    assert monthly(0) == -5000 and monthly(1, gift=50) == -4902
    assert threshold == 38 and monthly(37) < reference
    return {
        "no_match_reference_sen": reference,
        "matched_donors_to_reach_reference": threshold,
        "matched_net_sen": {n: monthly(n) for n in (0, 20, 37, 38, 50, 100)},
        "break_even_donors": next(n for n in range(1001) if monthly(n) >= 0),
    }


if __name__ == "__main__":
    print(sensitivity())
