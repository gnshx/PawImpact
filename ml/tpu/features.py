"""Shared CPU preprocessing. No model fitting in this module."""

import csv
import hashlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image
from sklearn.feature_extraction.text import HashingVectorizer

SEED = 20261221
HASHES = {
    "adoption": "589f0edc5cac690b64e123528025f7a5a571ffa096f620260187917b1c7c6e2b",
    "attention": "e4abd43ce55f42388d3bcb9cfcb97168c6a3387aa8dd694da1d3bf1bfac65d0c",
}
FLAGS = [
    "Subject Focus",
    "Eyes",
    "Face",
    "Near",
    "Action",
    "Accessory",
    "Group",
    "Collage",
    "Human",
    "Occlusion",
    "Info",
    "Blur",
]
FIELDS = {
    "Type": 3,
    "Breed1": 310,
    "Breed2": 310,
    "Color1": 8,
    "Color2": 8,
    "Color3": 8,
    "Gender": 4,
    "MaturitySize": 5,
    "FurLength": 4,
    "Vaccinated": 4,
    "Dewormed": 4,
    "Sterilized": 4,
    "Health": 4,
}
NUMERIC = ["Age", "Fee", "Quantity", "VideoAmt", "PhotoAmt"]


def read_table(path, task):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == HASHES[task]
    with path.open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def profile(rows):
    parts = []
    for field, size in FIELDS.items():
        idx = np.array([int(r[field]) for r in rows])
        parts.append(
            np.eye(size, dtype=np.float32)[np.where((idx >= 0) & (idx < size), idx, 0)]
        )
    parts.append(
        np.log1p(np.array([[float(r[k]) for k in NUMERIC] for r in rows], np.float32))
    )
    return np.concatenate(parts, axis=1)


def words(rows):
    return (
        HashingVectorizer(n_features=2048, ngram_range=(1, 2), dtype=np.float32)
        .transform(r["Description"] for r in rows)
        .toarray()
    )


def photo(path):
    if not path.exists():
        return np.zeros(235, np.float32), ()
    with Image.open(path) as image:
        small = image.convert("RGB").resize((32, 32), Image.Resampling.BILINEAR)
    pixels = np.array(small, dtype=np.float32) / 255
    thumb = np.asarray(small.convert("L").resize((9, 8)), dtype=np.int16)
    identities = (
        hashlib.sha256(small.tobytes()).digest(),
        np.packbits(thumb[:, 1:] > thumb[:, :-1]).tobytes(),
    )
    pooled = pixels.reshape(8, 4, 8, 4, 3).mean((1, 3)).ravel()
    hist = np.concatenate(
        [
            np.histogram(channel, bins=12, range=(0, 1))[0] / 1024
            for channel in pixels.transpose(2, 0, 1)
        ]
    )
    grad = np.abs(np.diff(pixels, axis=0)).mean((0, 1))
    return np.r_[pooled, hist, grad, pixels.std((0, 1)), 1].astype(
        np.float32
    ), identities


def images(rows, folder, key, suffix):
    paths = [folder / (row[key] + suffix) for row in rows]
    with ThreadPoolExecutor(8) as workers:
        results = []
        for i, result in enumerate(workers.map(photo, paths), 1):
            results.append(result)
            if i % 2000 == 0:
                print("decoded", i, flush=True)
    matrix = np.stack([x for x, _ in results])
    assert matrix[:, -1].mean() > 0.90, "Check image mount"
    return matrix, [ids for _, ids in results]


def partition(keys):
    parent = list(range(len(keys)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for i, group in enumerate(keys):
        for k in group:
            parent[find(i)] = find(seen.setdefault(k, i))
    groups = np.array([find(i) for i in range(len(keys))])
    ids = np.unique(groups)
    np.random.default_rng(SEED).shuffle(ids)
    fold = np.empty(len(keys), dtype=int)
    for j, part in enumerate(
        np.split(ids, [int(0.7 * len(ids)), int(0.85 * len(ids))])
    ):
        fold[np.isin(groups, part)] = j
    assert all(
        len(set(fold[np.array(list(v))])) == 1 for v in _members(groups).values()
    )
    return fold, groups


def _members(groups):
    buckets = {}
    for i, g in enumerate(groups):
        buckets.setdefault(g, []).append(i)
    return buckets


def standardize(x, fold):
    train = x[fold == 0]
    center = train.mean(0)
    scale = np.maximum(train.std(0), 0.05)
    return np.clip((x - center) / scale, -6, 6), center, scale
