"""Fetch the pinned model into ignored build storage and check every byte."""

import hashlib
import subprocess
from pathlib import Path

root = Path("artifacts/potion")
root.mkdir(exist_ok=True, parents=True)
base = "https://huggingface.co/minishlab/potion-base-8M/resolve/bf8b056651a2c21b8d2565580b8569da283cab23/"
for name, expected in {
    "model.safetensors": "f65d0f325faadc1e121c319e2faa41170d3fa07d8c89abd48ca5358d9a223de2",
    "vocab.txt": "1394523a67ddd404a825428018c0582a6998bcfa044ecbcbf1f4d71adb94c61c",
}.items():
    path = root / name
    if not path.exists():
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "3",
                "--max-time",
                "120",
                base + name,
                "-o",
                str(path),
            ],
            check=True,
        )
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit("Unexpected semantic artifact: " + name)
