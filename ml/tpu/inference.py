"""Portable NumPy scoring, restricted local artifacts only."""

import numpy as np


def predict(data, raw):
    x = np.clip((raw - data["center"]) / data["scale"], -6, 6)
    z = np.maximum(x @ data["w"] + data["b"], 0) @ data["out"] + data["bias"]
    if z.shape[1] == 1:
        return 1 / (1 + np.exp(-np.clip(z, -60, 60)))
    exp = np.exp(z - z.max(axis=1, keepdims=True))
    return exp / exp.sum(axis=1, keepdims=True)
