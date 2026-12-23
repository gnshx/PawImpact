"""Package a local review set. No Kaggle or other remote publication."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

subprocess.run([sys.executable, "scripts/release.py", "--video"], check=True)
items = [
    "docs/writeup.md",
    "ml/allocation.ipynb",
    "ml/milestones.ipynb",
    "artifacts/media/PawImpact.mp4",
    *(
        f"docs/gallery/{name}.png"
        for name in (
            "cover",
            "review",
            "matching",
            "discovery",
            "receipt",
            "planner",
            "awards",
        )
    ),
]
target = Path("artifacts/PawImpact-release-review.zip")
manifest = {}
with ZipFile(target, "w", ZIP_DEFLATED) as archive:
    for item in items:
        file = Path(item)
        assert file.resolve().is_relative_to(Path.cwd()) and not file.is_symlink()
        blob = file.read_bytes()
        manifest[file.name] = hashlib.sha256(blob).hexdigest()
        archive.writestr(file.name, blob)
    archive.writestr("checksums.json", json.dumps(manifest, indent=2))
with ZipFile(target) as archive:
    assert archive.testzip() is None
    assert set(archive.namelist()) == set(manifest) | {"checksums.json"}
    for name, digest in manifest.items():
        assert hashlib.sha256(archive.read(name)).hexdigest() == digest
print(target, len(manifest), "verified attachments")
