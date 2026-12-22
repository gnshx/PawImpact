"""Collect a finished private Kaggle run and verify its exports before use."""

import argparse
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

from ml.tpu.runtime import benchmark, digest, validate


def kaggle(*args):
    result = subprocess.run(
        ["kaggle", "kernels", *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=180,
        check=False,
    )
    if result.returncode:
        raise RuntimeError("Kaggle request failed for " + args[0])
    return result.stdout


def wait_for(job, minutes):
    stop = time.monotonic() + minutes * 60
    previous = None
    while True:
        try:
            status = kaggle("status", job)
            m = re.search(r"KernelWorkerStatus\.([A-Z_]+)", status)
            state = m.group(1) if m else "UNKNOWN"
        except (RuntimeError, subprocess.TimeoutExpired):
            state = "UNAVAILABLE"
        if state != previous:
            print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), state, flush=True)
        previous = state
        if state == "COMPLETE":
            return
        if state in {
            "CANCEL_REQUESTED",
            "CANCEL_ACKNOWLEDGED",
            "CANCELLED",
            "CANCELED",
        }:
            raise RuntimeError(
                f"Kaggle reported {state}. Collection stopped without retrying training."
            )
        if state in {"ERROR", "FAILED"}:
            raise RuntimeError("Training terminated. Inspect private logs.")
        if time.monotonic() >= stop:
            raise TimeoutError("No completed accelerator run yet")
        time.sleep(60)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version", type=int)
    parser.add_argument("--wait-minutes", type=int, default=0)
    parser.add_argument("--gpu", action="store_true")
    args = parser.parse_args()
    backend = "gpu" if args.gpu else "tpu"
    os.umask(0o077)
    source = Path("ml/tpu") / (
        "gpu-metadata.json" if args.gpu else "kernel-metadata.json"
    )
    kernel = json.loads(source.read_text())["id"]
    job = f"{kernel}/{args.version}"
    root = Path("artifacts") / backend
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"v{args.version}"
    if not target.exists():
        wait_for(job, args.wait_minutes)
        with tempfile.TemporaryDirectory(dir=root) as work:
            folder = Path(work)
            kaggle(
                "output",
                job,
                "-p",
                str(folder),
                "--file-pattern",
                r"^(report\.json|(adoption|species|attention)-(text|flags|profile|fusion)\.npz)$",
            )
            validate(folder, backend=backend)
            folder.rename(target)
    report = validate(target, backend=backend)
    print("Verified", job, "digest", digest(target / "report.json"))
    for name in ["adoption", "attention", "species"]:
        record = report[name]
        print(
            name,
            "validation selection",
            record["selected"],
            "test rows",
            record["sizes"][2],
        )
        for model, results in record["models"].items():
            print(model, results["test"])
        print("Best network versus baseline", record["difference_ci"])
    benchmark(target, report)


if __name__ == "__main__":
    main()
