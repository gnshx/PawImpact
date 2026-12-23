import numpy as np
import pytest

from ml.animal_forecast import DAY, delta, example, split


def test_feature_cutoff_and_label_window():
    base = example([0, DAY - 1])
    assert base[1] == 0
    for t in [DAY, 3 * DAY - 1]:
        assert example([t, DAY - 1, 0]) == (base[0], 1)
    assert example([0, DAY - 1, 3 * DAY]) == base
    assert example([DAY])[0] == example([])[0]
    with pytest.raises(ValueError):
        example([-1])


def test_time_embargo():
    assert split("2022-10-30") == "train"
    assert split("2022-11-02") == "embargo"
    assert split("2022-11-03") == "validation"
    assert split("2022-11-09") == "embargo"
    assert split("2022-11-12") == "test"


def test_paired_difference():
    y = np.array([0, 1])
    p = np.array([0.2, 0.8])
    assert delta(y, p, p) == [0.0, 0.0, 0.0]
    assert max(delta(y, p, 1 - p)) < 0


def test_window_embargo():
    from datetime import date

    from ml.forecast_windows import cohort

    start = date(2022, 11, 1)
    assert cohort("2022-10-28", start) == "train"
    for day in (29, 30, 31):
        assert cohort(f"2022-10-{day}", start) == "embargo"
    assert cohort("2022-11-01", start) == "test"
    assert cohort("2022-11-05", start) == "test"
    assert cohort("2022-11-06", start) == "embargo"
