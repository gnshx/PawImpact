"""Local release material checks. Never publish or sign in."""

import json
import re
import struct
import subprocess
import sys
from pathlib import Path

import nbformat

for notebook in ("ml/allocation.ipynb", "ml/milestones.ipynb"):
    book = nbformat.read(notebook, as_version=4)
    nbformat.validate(book)
    for cell in book.cells:
        assert not cell.get("outputs") and not cell.get("attachments")
        assert not re.search(
            r"(?i)bearer |api[_-]?key|password|/home/|access_token", cell.source
        )
        assert "artifacts/" not in cell.source
words = len(Path("docs/writeup.md").read_text().split())
assert 0 < words <= 1500
print("Writeup words", words)
for name in (
    "cover",
    "review",
    "matching",
    "discovery",
    "receipt",
    "planner",
    "awards",
):
    image = Path(f"docs/gallery/{name}.png").read_bytes()
    assert image.startswith(b"\x89PNG\r\n\x1a\n")
    width, height = struct.unpack(">II", image[16:24])
    assert width == 1440 and height >= 900
    print(name, width, height)
for file in subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\x00"):
    assert not file.startswith("artifacts/") and not file.endswith(
        (".pem", ".dump", ".env", ".webm")
    )
if "--video" in sys.argv:
    video = "artifacts/media/PawImpact.mp4"
    result = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_format",
                "-show_streams",
                "-of",
                "json",
                video,
            ]
        )
    )
    length = float(result["format"]["duration"])
    assert 0 < length <= 180
    assert result["streams"][0]["codec_name"] == "h264"
    subprocess.run(
        ["ffmpeg", "-xerror", "-v", "error", "-i", video, "-f", "null", "-"], check=True
    )
    print("Verified H.264 duration", length)
