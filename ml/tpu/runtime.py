"""Local, non-commercial research inference. No network, partner records or payment logic."""

import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter_ns
from zipfile import ZipFile

import numpy as np

from ml.tpu.features import FLAGS, HASHES, SEED, photo, profile, words
from ml.tpu.inference import predict

SHAPES = {
    "attention": (1, {"flags": 12, "fusion": 247}),
    "adoption": (5, {"profile": 681, "fusion": 2964}),
    "species": (2, {"text": 2048, "fusion": 2283}),
}
SIZES = {"attention": 9912, "adoption": 14993, "species": 14993}


def verify(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_weights(path, expected, features, classes):
    verify(
        path.stat().st_size < 8_000_000 and digest(path) == expected,
        "Wrong artifact digest",
    )
    shapes = {
        "center": (features,),
        "scale": (features,),
        "w": (features, 128),
        "b": (128,),
        "out": (128, classes),
        "bias": (classes,),
    }
    with ZipFile(path) as z:
        verify(
            len(z.infolist()) == 6
            and sum(i.file_size for i in z.infolist()) < 8_000_000,
            "Invalid archive size",
        )
    with np.load(path, allow_pickle=False) as source:
        verify(set(source.files) == set(shapes), "Unexpected keys")
        data = {name: source[name] for name in shapes}
    for name, x in data.items():
        verify(
            x.shape == shapes[name] and x.dtype == np.float32 and np.isfinite(x).all(),
            "Invalid parameter " + name,
        )
    verify(np.all(data["scale"] > 0), "Invalid scale")
    return data


def validate(directory, pin=None, backend="tpu"):
    report = directory / "report.json"
    if pin:
        verify(digest(report) == pin, "Report hash mismatch")
    r = json.loads(report.read_text())
    verify(
        backend in {"tpu", "gpu"}
        and r["backend"] == backend
        and len(r["hardware"]) > 0
        and r["hashes"] == HASHES
        and r["seed"] == SEED,
        "Invalid provenance",
    )
    verify(
        r["adoption"]["split_digest"] == r["species"]["split_digest"],
        "Inconsistent split",
    )
    for task, (classes, variants) in SHAPES.items():
        item = r[task]
        verify(
            len(item["sizes"]) == 3
            and min(item["sizes"]) > 0
            and sum(item["sizes"]) == SIZES[task],
            "Incorrect sample size",
        )
        verify(
            all(0 < g <= n for g, n in zip(item["groups"], item["sizes"], strict=True)),
            "Invalid group sizes",
        )
        models = item["models"]
        verify(set(models) == set(variants) | {"constant"}, "Missing comparison")
        verify(
            item["selected"] == min(models, key=lambda k: models[k]["validation"]),
            "Incorrect selection",
        )
        for name, model in models.items():
            scores = [model["validation"], *model["test"].values()]
            verify(all(x is None or np.isfinite(x) for x in scores), "Invalid score")
            if name != "constant":
                verify(
                    model["features"] == variants[name]
                    and 1 <= model["best_epoch"] <= 30,
                    "Invalid model",
                )
                load_weights(
                    directory / f"{task}-{name}.npz",
                    model["sha256"],
                    variants[name],
                    classes,
                )
    return r


def features(task, name, row, image):
    pix = (
        photo(image)[0][None, :]
        if image is not None
        else np.zeros((1, 235), np.float32)
    )
    if task == "attention":
        flags = np.array([[row[k] for k in FLAGS]], np.float32)
        verify(np.isin(flags, [0, 1]).all(), "Flags must be binary")
        if name == "fusion":
            verify(pix[0, -1] == 1, "Photo required")
        return np.c_[flags, pix] if name == "fusion" else flags
    if task == "species":
        text = words([row])
        return np.c_[text, pix] if name == "fusion" else text
    return (
        np.c_[profile([row]), words([row]), pix] if name == "fusion" else profile([row])
    )


def infer(directory, report, task, row, image=None):
    name = report[task]["selected"]
    verify(name != "constant", "No network beat baseline on validation. Abstaining.")
    classes, variants = SHAPES[task]
    expected = report[task]["models"][name]["sha256"]
    data = load_weights(
        directory / f"{task}-{name}.npz", expected, variants[name], classes
    )
    x = features(task, name, row, image)
    verify(np.isfinite(x).all(), "Invalid feature value")
    y = predict(data, x)[0]
    verify(np.isfinite(y).all(), "Invalid prediction")
    result = {"task": task, "model": name, "scope": "research proxy only"}
    if task == "attention":
        result["attention_score"] = float(y[0] * 100)
    else:
        labels = ["dog", "cat"] if task == "species" else [str(i) for i in range(5)]
        result["class_scores"] = dict(zip(labels, y.tolist(), strict=True))
    return result


def benchmark(directory, report):
    for task, (classes, variants) in SHAPES.items():
        for name, width in variants.items():
            model = report[task]["models"][name]
            data = load_weights(
                directory / f"{task}-{name}.npz", model["sha256"], width, classes
            )
            batch = (
                np.random.default_rng(SEED).normal(size=(1, width)).astype(np.float32)
            )
            predict(data, batch)
            times = []
            for _ in range(500):
                start = perf_counter_ns()
                out = predict(data, batch)
                times.append((perf_counter_ns() - start) / 1e6)
                verify(np.isfinite(out).all(), "Invalid output")
            print(
                task,
                name,
                "single-row score p50/p95 ms",
                np.percentile(times, [50, 95]).round(4).tolist(),
            )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    p.add_argument(
        "--pin", help="Trusted SHA256 of report.json, required for inference"
    )
    p.add_argument("--task", choices=SHAPES)
    p.add_argument("--input", type=Path)
    p.add_argument("--image", type=Path)
    p.add_argument("--gpu", action="store_true")
    args = p.parse_args()
    report = validate(args.directory, args.pin, "gpu" if args.gpu else "tpu")
    if args.task:
        verify(args.pin and args.input, "Pass --pin and --input")
        print(
            json.dumps(
                infer(
                    args.directory,
                    report,
                    args.task,
                    json.loads(args.input.read_text()),
                    args.image,
                )
            )
        )
    else:
        print("Report digest", digest(args.directory / "report.json"))
        benchmark(args.directory, report)


if __name__ == "__main__":
    main()
