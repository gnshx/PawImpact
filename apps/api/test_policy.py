import pytest
from hypothesis import given
from hypothesis import strategies as st

from apps.api.policy import LIMIT, award, rank

sen = st.integers(0, LIMIT)


@given(sen, sen, sen, sen)
def test_caps(d, g, b, c):
    m = award(d, g, b, c)
    assert 0 <= m <= d and m <= g and m <= b and m <= c and m in (d, g, b, c)
    assert award(d, g, b, c, False) == 0


@pytest.mark.parametrize("bad", [True, 1.2, -1, LIMIT + 1, 2**64])
def test_bounds(bad):
    with pytest.raises(ValueError):
        award(bad, 0, 0, 0)


def test_fallback():
    row = {"id": 1, "goal": 100, "raised": 0}
    assert rank(row, "unknown") == rank(row) == (-0.4, "1")
    assert rank(dict(row, species="Cat"), "Cat") < rank(row, "Cat")
    assert award(100, 0, 100, 100) == 0


def test_optimal_against_enumeration():
    from itertools import product

    from apps.api.policy import waterfill

    for caps in product(range(4), repeat=3):
        choices = list(product(*(range(cap + 1) for cap in caps)))
        for budget in range(10):
            expected = max(sorted(x) for x in choices if sum(x) <= budget)
            assert sorted(waterfill(caps, budget)) == expected
    assert waterfill([4, 4, 4], 5) == [2, 2, 1]
