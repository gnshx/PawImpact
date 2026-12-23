"""Fit on original procedural patterns. Evaluate on separate Oxford pet photos."""

import hashlib
from io import BytesIO
from math import exp
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFilter

from apps.api.focus import WEIGHTS, features, likely_blur


def jpeg(img):
    data = BytesIO()
    img.save(data, "JPEG", quality=86)
    return Image.open(BytesIO(data.getvalue())).convert("L")


def training():
    rng = Random(772)
    for _ in range(240):
        img = Image.new("L", (256, 192), rng.randrange(256))
        draw = ImageDraw.Draw(img)
        for _ in range(rng.randint(30, 250)):
            x, y = rng.randrange(256), rng.randrange(192)
            box = (x, y, x + rng.randint(2, 100), y + rng.randint(2, 100))
            rng.choice([draw.ellipse, draw.rectangle])(box, fill=rng.randrange(256))
        if rng.random() < 0.25:
            size = rng.randint(8, 38)
            img.putdata(
                [
                    255 * ((x // size + y // size) % 2)
                    for y in range(192)
                    for x in range(256)
                ]
            )
        for label, radius in enumerate((rng.uniform(0, 0.8), rng.uniform(1.6, 3.5))):
            yield features(jpeg(img.filter(ImageFilter.GaussianBlur(radius)))), label


def fit():
    rows = list(training())
    w = [0.0, 0.0, 0.0]
    for _ in range(400):
        for x, y in rows:
            pred = 1 / (1 + exp(-sum(a * b for a, b in zip(x, w, strict=True))))
            for i, v in enumerate(x):
                w[i] += 0.02 * ((y - pred) * v - 0.0005 * w[i])
    return tuple(round(a, 8) for a in w)


if __name__ == "__main__":
    weights = fit()
    print(weights)
    assert weights == WEIGHTS
    digest = hashlib.sha256()
    flags = [0, 0]
    for i in range(100):
        raw = Path(f"artifacts/blur/{i}.jpg").read_bytes()
        digest.update(hashlib.sha256(raw).digest())
        img = Image.open(BytesIO(raw)).convert("L")
        img.thumbnail((256, 256))
        for k, photo in enumerate((img, img.filter(ImageFilter.GaussianBlur(2)))):
            flags[k] += int(likely_blur(jpeg(photo)))
    print(digest.hexdigest(), flags)
