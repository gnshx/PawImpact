"""Compare whole words using pinned Potion vectors. Raw model stays outside Git."""

import math
import mmap
import struct
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "artifacts" / "potion"
if not ROOT.exists():
    ROOT = Path(__file__).parent / "potion"


@lru_cache(maxsize=1)
def model():
    words = (ROOT / "vocab.txt").read_text().splitlines()
    with (ROOT / "model.safetensors").open("rb") as f:
        data = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    return (
        dict(zip(words, range(len(words)), strict=True)),
        data,
        8 + int.from_bytes(data[:8], "little"),
    )


def vector(word):
    ids, data, start = model()
    if word not in ids:
        return None
    v = struct.unpack_from("<256f", data, start + 1024 * ids[word])
    norm = math.hypot(*v)
    return tuple(x / norm for x in v) if norm else None


def similarity(a, b):
    x, y = vector(a), vector(b)
    return math.sumprod(x, y) if x and y else 0


def related(q, doc):
    if not (ROOT / "model.safetensors").exists() or len(q) > 8:
        return []
    missing = q.keys() - doc.keys()
    if len(missing) != 1:
        return []
    term = next(iter(missing))
    if (
        len(term) < 3
        or not term.isalpha()
        or term in {"not", "never", "without", "none", "negative"}
    ):
        return []
    score, match = max(
        ((similarity(term, w), w) for w in list(doc)[:100] if w.isalpha()),
        default=(0, ""),
    )
    return [term, match] if score >= 0.60 else []
