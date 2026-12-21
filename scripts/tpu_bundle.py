"""Assemble only audited source files for a private Kaggle TPU job."""

import hashlib
import json
import re
from pathlib import Path

source = Path("ml/tpu")
target = Path("artifacts/tpu/job")
target.mkdir(parents=True, exist_ok=True)
parts = []
for name in ("features", "inference", "evaluation", "network", "train"):
    content = (source / f"{name}.py").read_text()
    parts.append(
        re.sub(
            r"^from ml\.tpu\..*? import (?:\([^)]*\)|[^\n]+)",
            "",
            content,
            flags=re.MULTILINE,
        )
    )
code = "\n\n".join(parts)
compile(code, "train.py", "exec")
assert "from ml." not in code
meta = json.loads((source / "kernel-metadata.json").read_text())
assert meta["is_private"] and meta["enable_tpu"] and not meta["enable_internet"]
(target / "train.py").write_text(code)
(target / "kernel-metadata.json").write_text(json.dumps(meta))
assert sorted(p.name for p in target.iterdir()) == ["kernel-metadata.json", "train.py"]
print(hashlib.sha256(code.encode()).hexdigest())
