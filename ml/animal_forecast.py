"""Offline academic benchmark only. No model, identifiers or campaign rows exported."""

import csv
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

URL = "https://zenodo.org/records/8287320/files/raw_data.csv?download=1"
DIGEST = "28656b9827076b7780f00f7edb4b0ba9ab6f4f4a9d09ed7fc25c03557a5d310b"
DAY = 86400


def source():
    path = Path("artifacts/mdcc/raw.csv")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with urlopen(URL, timeout=120) as response:
            data = response.read(75082106)
        if hashlib.sha256(data).hexdigest() != DIGEST:
            raise ValueError("Unexpected MDCC download")
        with path.open("xb") as out:
            path.chmod(0o600)
            out.write(data)
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != DIGEST:
            raise ValueError("Unexpected MDCC version")
    return path


def example(times):
    if any(not isinstance(t, int) or t < 0 for t in times):
        raise ValueError("Bad time offset")
    early = sorted(t for t in times if t < DAY)
    features = [
        np.log1p(len(early)),
        (DAY - early[-1]) / DAY if early else 1,
        early[0] / DAY if early else 1,
        len({t // 3600 for t in early}),
        np.log1p(sum(t >= 18 * 3600 for t in early)),
    ]
    return features, int(any(DAY <= t < 3 * DAY for t in times))


def split(date):
    if date < "2022-10-31":
        return "train"
    if "2022-11-03" <= date < "2022-11-09":
        return "validation"
    if date >= "2022-11-12":
        return "test"
    return "embargo"


def dataset(assign=split):
    csv.field_size_limit(10000000)
    audit = Counter()
    seen = set()
    ids = set()
    rows = []
    with source().open(encoding="utf8", newline="") as f:
        for r in csv.DictReader(f):
            audit["total"] += 1
            if r["category"] != "Animals":
                continue
            audit["animals"] += 1
            if r["campaign_id"] in ids:
                raise ValueError("Duplicate ID")
            ids.add(r["campaign_id"])
            text = " ".join(r["clean_description"].casefold().split())
            fingerprint = hashlib.sha256(text.encode()).digest() if text else None
            date = datetime.fromisoformat(r["launch_date"]).date().isoformat()
            times = json.loads(r["donation_time"])
            if not times:
                audit["empty_histories"] += 1
            rows.append((date, fingerprint, times, r["country"] == "US"))
    groups = {name: [] for name in ("train", "validation", "test")}
    for date, key, times, us in sorted(rows, key=lambda x: x[0]):
        if min(times, default=0) < 0:
            audit["negative_offsets"] += 1
            continue
        if key and key in seen:
            audit["repeat_description"] += 1
            continue
        if key:
            seen.add(key)
        group = assign(date)
        audit[group] += 1
        if group != "embargo":
            groups[group].append((*example(times), us))
    return dict(audit), {k: tuple(map(np.array, zip(*v))) for k, v in groups.items()}


def scores(y, p):
    return {
        "n": len(y),
        "rate": float(y.mean()),
        "mean_prediction": float(p.mean()),
        "log_loss": log_loss(y, p, labels=[0, 1]),
        "brier": brier_score_loss(y, p),
        "auc": roc_auc_score(y, p) if len(set(y)) == 2 else None,
    }


def delta(y, p, base):
    def loss(q):
        q = np.clip(q, 1e-15, 1 - 1e-15)
        return -np.where(y, np.log(q), np.log1p(-q))

    diff = loss(p) - loss(base)
    samples = np.random.default_rng(47).choice(diff, (2000, len(y))).mean(axis=1)
    return [float(diff.mean()), *np.quantile(samples, [0.025, 0.975]).tolist()]


def run():
    audit, groups = dataset()
    x, y, _ = groups["train"]
    predictions = {}
    for name, (features, target, _) in groups.items():
        if name != "train":
            predictions[name] = {"constant": np.full(len(target), y.mean())}
    for label, model, width in [
        ("count", make_pipeline(StandardScaler(), LogisticRegression()), 1),
        ("timing", make_pipeline(StandardScaler(), LogisticRegression()), 5),
        (
            "trees",
            HistGradientBoostingClassifier(
                max_iter=60,
                max_leaf_nodes=7,
                min_samples_leaf=35,
                learning_rate=0.05,
                random_state=47,
            ),
            5,
        ),
    ]:
        model.fit(x[:, :width], y)
        for group, preds in predictions.items():
            preds[label] = model.predict_proba(groups[group][0][:, :width])[:, 1]
    valid = {
        k: scores(groups["validation"][1], p)
        for k, p in predictions["validation"].items()
    }
    chosen = min(valid, key=lambda k: valid[k]["log_loss"])
    x, y, us = groups["test"]
    pred = predictions["test"]
    p = pred[chosen]
    slices = {"quiet": x[:, 0] == 0, "active": x[:, 0] > 0, "US": us, "other": ~us}
    return {
        "sha256": DIGEST,
        "audit": audit,
        "train_rate": float(groups["train"][1].mean()),
        "validation": valid,
        "selected": chosen,
        "test": {k: scores(y, q) for k, q in pred.items()},
        "selected_minus_baselines_log_loss": {
            k: delta(y, p, pred[k]) for k in ("constant", "count")
        },
        "test_slices": {
            k: scores(y[m], p[m]) if m.sum() >= 30 else {"n": int(m.sum())}
            for k, m in slices.items()
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
