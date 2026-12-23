"""Retrospective time robustness check. Never exports campaign predictions."""

import json
from datetime import date, timedelta

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from .animal_forecast import DIGEST, dataset, delta, scores


def cohort(day, start):
    launched = date.fromisoformat(day)
    if launched < start - timedelta(days=3):
        return "train"
    if start <= launched < start + timedelta(days=5):
        return "test"
    return "embargo"


def evaluate(start):
    _, parts = dataset(lambda day: cohort(day, start))
    x, y, _ = parts["train"]
    future, target, _ = parts["test"]
    model = HistGradientBoostingClassifier(
        max_iter=60,
        max_leaf_nodes=7,
        min_samples_leaf=35,
        learning_rate=0.05,
        random_state=47,
    )
    p = model.fit(x, y).predict_proba(future)[:, 1]
    base = np.full(len(target), y.mean())
    return {
        "start": str(start),
        "training": len(y),
        "trees": scores(target, p),
        "constant": scores(target, base),
        "log_loss_difference": delta(target, p, base),
    }


if __name__ == "__main__":
    results = [evaluate(date(2022, 11, 1) + timedelta(days=5 * i)) for i in range(4)]
    print(json.dumps({"source": DIGEST, "windows": results}, indent=2, allow_nan=False))
