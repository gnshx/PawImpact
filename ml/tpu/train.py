"""Private research only. Launch with scripts/tpu_bundle.py."""

import hashlib
import json
import platform
from pathlib import Path

import jax
import numpy as np
import sklearn

from ml.tpu.evaluation import interval, metrics, score
from ml.tpu.features import (
    FLAGS,
    HASHES,
    SEED,
    images,
    partition,
    profile,
    read_table,
    standardize,
    words,
)
from ml.tpu.inference import predict
from ml.tpu.network import fit


def run_task(task, y, classes, variants, fold, groups, pixels):
    tr, va, te = [fold == k for k in range(3)]
    const = (
        np.array([y[tr].mean() / 100])
        if classes == 1
        else np.bincount(y[tr], minlength=classes) / tr.sum()
    )
    baseline = np.broadcast_to(const, (len(y), classes))
    record = {
        "sizes": [int(mask.sum()) for mask in (tr, va, te)],
        "groups": [len(set(groups[mask])) for mask in (tr, va, te)],
        "split_digest": hashlib.sha256(fold.astype("uint8").tobytes()).hexdigest(),
        "missing_images": int((pixels[:, -1] == 0).sum()),
        "models": {},
    }
    models = record["models"]
    models["constant"] = {"validation": score(y[va], baseline[va])}
    for name, raw in variants.items():
        print("fit", task, name, raw.shape, flush=True)
        x, center, scale = standardize(raw, fold)
        weights, epoch, elapsed = fit(x, y, fold, classes)
        path = Path(f"{task}-{name}.npz")
        np.savez_compressed(
            path,
            center=center,
            scale=scale,
            w=weights[0],
            b=weights[1],
            out=weights[2],
            bias=weights[3],
        )
        with np.load(path, allow_pickle=False) as data:
            validation = predict(data, raw[va])
        models[name] = {
            "validation": score(y[va], validation),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "best_epoch": epoch,
            "seconds": elapsed,
            "features": raw.shape[1],
        }
        print(name, models[name], flush=True)
    choice = min(variants, key=lambda k: models[k]["validation"])
    record["best_network"] = choice
    record["selected"] = min(models, key=lambda k: models[k]["validation"])
    for name, model in models.items():
        if name == "constant":
            result = baseline[te]
        else:
            with np.load(f"{task}-{name}.npz", allow_pickle=False) as data:
                result = predict(data, variants[name][te])
        model["test"] = metrics(y[te], result)
        if name == choice:
            record["difference_ci"] = interval(y[te], result, baseline[te], groups[te])
            record["slices"] = {}
            for label, mask in [
                ("missing", pixels[te, -1] == 0),
                ("present", pixels[te, -1] > 0),
            ]:
                if mask.any():
                    record["slices"][label] = {
                        "n": int(mask.sum()),
                        "primary": score(y[te][mask], result[mask]),
                    }
    print("finished", task, choice, flush=True)
    return record


def sources(root):
    for base in (
        root / "competitions" / "petfinder-ai-fur-good",
        root / "petfinder-ai-fur-good",
        root,
    ):
        pair = {
            "adoption": base / "petfinder-adoption-prediction/train/train.csv",
            "attention": base / "petfinder-pawpularity-score/train.csv",
        }
        if all(p.exists() for p in pair.values()):
            return pair
    tables = {}
    for p in root.rglob("train.csv"):
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        for task, expected in HASHES.items():
            if digest == expected:
                tables[task] = p
    assert len(tables) == 2, "Missing competition tables"
    return tables


def folder_for(base, example):
    for name in (
        "train",
        "train_images",
        "train/train_images",
        "train/imgs",
        "train/train",
    ):
        folder = base / name
        if (folder / example).is_file():
            return folder
    return next(base.rglob(example)).parent


def main():
    print("Devices", jax.devices(), flush=True)
    assert jax.default_backend() == "tpu" and jax.process_count() == 1
    report = {
        "hardware": [str(device) for device in jax.local_devices()],
        "backend": jax.default_backend(),
        "seed": SEED,
        "versions": {
            "python": platform.python_version(),
            "jax": jax.__version__,
            "numpy": np.__version__,
            "sklearn": sklearn.__version__,
        },
        "hashes": HASHES,
    }

    def save():
        Path("report.json").write_text(
            json.dumps(report, default=float, allow_nan=False, indent=2)
        )

    tables = sources(Path("/kaggle/input"))
    print("tables", tables, flush=True)
    path = tables["attention"]
    rows = read_table(path, "attention")
    pixels, keys = images(
        rows, folder_for(path.parent, rows[0]["Id"] + ".jpg"), "Id", ".jpg"
    )
    fold, groups = partition(keys)
    x = np.array([[r[k] for k in FLAGS] for r in rows], np.float32)
    report["attention"] = run_task(
        "attention",
        np.array([int(r["Pawpularity"]) for r in rows]),
        1,
        {"flags": x, "fusion": np.c_[x, pixels]},
        fold,
        groups,
        pixels,
    )
    save()
    path = tables["adoption"]
    rows = read_table(path, "adoption")
    example = next(r["PetID"] + "-1.jpg" for r in rows if float(r["PhotoAmt"]) > 0)
    pixels, keys = images(
        rows, folder_for(path.parent.parent, example), "PetID", "-1.jpg"
    )
    fold, groups = partition([(r["RescuerID"], *ids) for r, ids in zip(rows, keys)])
    x = profile(rows)
    text = words(rows)
    report["adoption"] = run_task(
        "adoption",
        np.array([int(r["AdoptionSpeed"]) for r in rows]),
        5,
        {"profile": x, "fusion": np.c_[x, text, pixels]},
        fold,
        groups,
        pixels,
    )
    save()
    report["species"] = run_task(
        "species",
        np.array([int(r["Type"]) - 1 for r in rows]),
        2,
        {"text": text, "fusion": np.c_[text, pixels]},
        fold,
        groups,
        pixels,
    )
    save()


if __name__ == "__main__":
    main()
