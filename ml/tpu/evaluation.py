import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import average_precision_score, cohen_kappa_score

from ml.tpu.features import SEED


def errors(y, p):
    if p.shape[1] == 1:
        return (y - 100 * p[:, 0]) ** 2
    return -np.log(np.maximum(p[np.arange(len(y)), y], 1e-8))


def score(y, p):
    value = errors(y, p).mean()
    return np.sqrt(value) if p.shape[1] == 1 else value


def metrics(y, p):
    if p.shape[1] == 1:
        pred = 100 * p[:, 0]
        return {
            "rmse": score(y, p),
            "mae": np.abs(pred - y).mean(),
            "spearman": float(spearmanr(y, pred).statistic)
            if np.ptp(pred) > 0
            else None,
        }
    guess = p.argmax(1)
    result = {"log_loss": score(y, p), "accuracy": (guess == y).mean()}
    if p.shape[1] == 5:
        result.update(
            qwk=cohen_kappa_score(y, guess, labels=list(range(5)), weights="quadratic"),
            ordinal_mae=np.abs(guess - y).mean(),
        )
    else:
        result.update(
            dog_ap=average_precision_score(y == 0, p[:, 0]),
            cat_ap=average_precision_score(y == 1, p[:, 1]),
        )
    return result


def interval(y, p, base, g):
    rng = np.random.default_rng(SEED + 1)
    _, index = np.unique(g, return_inverse=True)
    counts = np.bincount(index)
    a, b = [np.bincount(index, weights=errors(y, q)) for q in (p, base)]
    values = []
    for _ in range(1000):
        chosen = rng.integers(len(counts), size=len(counts))
        den = counts[chosen].sum()
        u, v = a[chosen].sum() / den, b[chosen].sum() / den
        values.append(np.sqrt(u) - np.sqrt(v) if p.shape[1] == 1 else u - v)
    return np.percentile(values, [2.5, 97.5]).tolist()
