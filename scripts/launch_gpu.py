"""Wait only on Kaggle's explicit free GPU concurrency limit. Never cancel jobs."""

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

JOB = Path("artifacts/gpu/job")
EXPECTED = "7e7b401d98f449e13c2ba0d9fc6ddc7040335b4546ca320c2e9206ff450ac757"


def submit():
    if {p.name for p in JOB.iterdir()} != {"train.py", "kernel-metadata.json"}:
        raise ValueError("Unexpected upload contents")
    meta = json.loads((JOB / "kernel-metadata.json").read_text())
    if (
        meta != json.loads(Path("ml/tpu/gpu-metadata.json").read_text())
        or not meta["is_private"]
        or meta["enable_internet"]
        or not meta["enable_gpu"]
    ):
        raise ValueError("Check job metadata")
    if hashlib.sha256((JOB / "train.py").read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Training source changed")
    check = subprocess.run(
        ["kaggle", "kernels", "status", meta["id"]],
        text=True,
        capture_output=True,
        check=False,
        timeout=60,
    )
    info = check.stdout + check.stderr
    if "KernelWorkerStatus." in info:
        print("Job already exists. No duplicate.", flush=True)
        return True
    if "404 Client Error" not in info:
        raise RuntimeError("Unexpected status. Check manually.")
    result = subprocess.run(
        [
            "kaggle",
            "kernels",
            "push",
            "-p",
            str(JOB),
            "--accelerator",
            "NvidiaTeslaT4",
            "-t",
            "3600",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
    )
    response = result.stdout + result.stderr
    if "Maximum batch GPU session count" in response:
        return False
    if "successfully pushed" not in response:
        raise RuntimeError("Unconfirmed submission. Check job before retry.")
    print("Submitted", meta["id"], flush=True)
    return True


if __name__ == "__main__":
    for _ in range(360):
        if submit():
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "ml.tpu.collect",
                    "1",
                    "--gpu",
                    "--wait-minutes",
                    "720",
                ],
                check=True,
            )
            break
        print(
            time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "No free batch slot",
            flush=True,
        )
        time.sleep(120)
    else:
        raise TimeoutError("No free GPU slot")
