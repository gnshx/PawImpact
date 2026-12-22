"""CPU-only verification of the training contract. No parameter updates."""

import runpy
from pathlib import Path

import jax
import numpy as np
import pytest
from PIL import Image

from ml.tpu.evaluation import interval, metrics
from ml.tpu.features import (
    FIELDS,
    NUMERIC,
    partition,
    photo,
    profile,
    standardize,
    words,
)
from ml.tpu.inference import predict
from ml.tpu.network import fit, forward


def test_connected_groups():
    keys = [
        ("rescuer1", b"a"),
        ("rescuer2", b"a"),
        ("rescuer2", b"b"),
        ("rescuer3", b"b"),
    ] + [(str(i),) for i in range(100)]
    split, groups = partition(keys)
    assert len(set(groups[:4])) == 1
    assert len(set(split[:4])) == 1 and set(split) == {0, 1, 2}
    np.testing.assert_array_equal(partition(keys)[0], split)


def test_profile():
    row = {field: "1" for field in [*FIELDS, *NUMERIC]}
    a = {
        **row,
        "Name": "Synthetic",
        "AdoptionSpeed": "1",
        "Description": "cat food",
        "RescuerID": "a",
    }
    b = {**a, "AdoptionSpeed": "3", "Name": "Other", "RescuerID": "b"}
    np.testing.assert_array_equal(profile([a]), profile([b]))
    np.testing.assert_array_equal(words([a]), words([{**b, "Type": "2"}]))
    assert profile([row]).shape == (1, 681) and words([a]).shape == (1, 2048)


def test_pixel_identity(tmp_path):
    blank = tmp_path / "missing.png"
    assert photo(blank)[1] == ()
    Image.new("RGB", (64, 48), (120, 0, 255)).save(blank)
    image, keys = photo(blank)
    assert image.shape == (235,) and image[-1] == 1 and len(keys) == 2
    assert keys == photo(blank)[1]


@pytest.mark.parametrize("classes", [1, 2, 5])
def test_portable_forward(classes):
    r = np.random.default_rng(33)
    raw = r.normal(size=(8, 8)).astype("float32")
    raw[7] = 100
    x, center, scale = standardize(raw, np.array([0] * 6 + [1, 2]))
    np.testing.assert_allclose(center, raw[:6].mean(0))
    params = [
        r.normal(size=shape).astype("float32")
        for shape in ((8, 8), (8,), (8, classes), (classes,))
    ]
    model = dict(zip(["w", "b", "out", "bias"], params))
    exported = predict({**model, "center": center, "scale": scale}, raw)
    np.testing.assert_allclose(
        exported, np.asarray(forward(params, x, classes)), atol=2e-6
    )
    if classes > 1:
        np.testing.assert_allclose(exported.sum(1), 1, atol=1e-6)


def test_metrics():
    y = np.array([1, 0, 1, 0])
    p = np.array([[0.1, 0.9], [0.8, 0.2]] * 2)
    assert metrics(y, p)["accuracy"] == 1
    assert interval(y, p, p, np.array([1, 1, 2, 2])) == [0, 0]
    assert metrics(y, p[:, :1])["rmse"] == pytest.approx(np.sqrt((81 + 6400) / 2))


def test_cpu_guard():
    if jax.default_backend() == "cpu":
        with pytest.raises(AssertionError, match="No training"):
            fit(None, None, None, 5)


def test_offline_bundle():
    runpy.run_path("scripts/tpu_bundle.py")
    bundle = Path("artifacts/tpu/job/train.py")
    assert runpy.run_path(str(bundle))["SEED"] == 20261221


def test_artifact_guards(tmp_path):
    from ml.tpu.runtime import digest, load_weights

    file = tmp_path / "weights.npz"
    params = {
        k: np.ones(shape, np.float32)
        for k, shape in {
            "w": (12, 128),
            "center": (12,),
            "scale": (12,),
            "b": (128,),
            "bias": (1,),
            "out": (128, 1),
        }.items()
    }
    np.savez(file, **params)
    assert load_weights(file, digest(file), 12, 1)["w"].shape == (12, 128)
    with pytest.raises(ValueError):
        load_weights(file, "wrong", 12, 1)
    with pytest.raises(ValueError):
        load_weights(file, digest(file), 11, 1)
    params["scale"][0] = 0
    np.savez(file, **params)
    with pytest.raises(ValueError):
        load_weights(file, digest(file), 12, 1)


def test_modalities(tmp_path):
    from ml.tpu.features import FLAGS
    from ml.tpu.runtime import SHAPES, features

    image = tmp_path / "mock.png"
    Image.new("RGB", (32, 32)).save(image)
    row = {k: 1 for k in [*FLAGS, *FIELDS, *NUMERIC]}
    row["Description"] = "Synthetic example"
    for task, (_, variants) in SHAPES.items():
        for name, width in variants.items():
            assert features(task, name, row, image).shape == (1, width)
    with pytest.raises(ValueError):
        features("attention", "fusion", row, None)


def test_collection_gate(monkeypatch):
    from ml.tpu import collect

    for state, exc in [("QUEUED", TimeoutError), ("ERROR", RuntimeError)]:
        monkeypatch.setattr(
            collect, "kaggle", lambda *args, s=state: f"KernelWorkerStatus.{s}"
        )
        with pytest.raises(exc):
            collect.wait_for("fake-test", 0)
    monkeypatch.setattr(collect, "kaggle", lambda *args: "KernelWorkerStatus.COMPLETE")
    collect.wait_for("fake-test", 0)


@pytest.mark.parametrize(
    "state", ["CANCEL_REQUESTED", "CANCEL_ACKNOWLEDGED", "CANCELLED", "CANCELED"]
)
def test_collection_cancel(monkeypatch, state):
    from ml.tpu import collect

    monkeypatch.setattr(
        collect, "kaggle", lambda *args: f'job has status "KernelWorkerStatus.{state}"'
    )
    with pytest.raises(RuntimeError, match=state):
        collect.wait_for("fake-test", 0)


def test_gpu_bundle_and_no_cpu_fallback(monkeypatch):
    import json
    import sys
    from types import SimpleNamespace

    monkeypatch.setattr(sys, "argv", ["scripts/tpu_bundle.py", "--gpu"])
    runpy.run_path("scripts/tpu_bundle.py")
    folder = Path("artifacts/gpu/job")
    metadata = json.loads((folder / "kernel-metadata.json").read_text())
    assert metadata["enable_gpu"] and not metadata["enable_tpu"]
    assert metadata["is_private"] and not metadata["enable_internet"]
    code = runpy.run_path(str(folder / "train.py"))
    monkeypatch.setitem(
        sys.modules,
        "torch",
        SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: False)),
    )
    with pytest.raises(RuntimeError, match="GPU required"):
        code["hardware"]()


def test_launch_does_not_duplicate(monkeypatch):
    import sys

    monkeypatch.setattr(sys, "argv", ["scripts/tpu_bundle.py", "--gpu"])
    runpy.run_path("scripts/tpu_bundle.py")
    from subprocess import CompletedProcess

    from scripts import launch_gpu

    def status(*args, **kwargs):
        assert args[0][2] == "status"
        return CompletedProcess(args[0], 0, "KernelWorkerStatus.RUNNING", "")

    monkeypatch.setattr(launch_gpu.subprocess, "run", status)
    monkeypatch.setattr(launch_gpu, "JOB", Path("artifacts/gpu/job"))
    assert launch_gpu.submit()
