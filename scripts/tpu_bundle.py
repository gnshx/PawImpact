"""Assemble only audited source files for a private Kaggle TPU job."""

import hashlib
import json
import re
import sys
from pathlib import Path

import nbformat as nb

gpu = "--gpu" in sys.argv
accelerator = "gpu" if gpu else "tpu"
source = Path("ml/tpu")
target = Path("artifacts") / accelerator / "job"
target.mkdir(parents=True, exist_ok=True)
parts = []
for name in (
    "features",
    "inference",
    "evaluation",
    "gpu_network" if gpu else "network",
    "train",
):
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
meta = json.loads(
    (source / ("gpu-metadata.json" if gpu else "kernel-metadata.json")).read_text()
)
assert (
    meta["is_private"]
    and meta["enable_" + accelerator]
    and not meta["enable_gpu" if not gpu else "enable_tpu"]
    and not meta["enable_internet"]
)
(target / "train.py").write_text(code)
(target / "kernel-metadata.json").write_text(json.dumps(meta))
assert sorted(p.name for p in target.iterdir()) == ["kernel-metadata.json", "train.py"]
print(hashlib.sha256(code.encode()).hexdigest())

# Keep a source-only Kaggle notebook in sync with the submitted script.

titles = [
    "Features and data boundaries",
    "Portable NumPy inference",
    "Held-out metrics and paired group bootstrap",
    "CUDA network" if gpu else "Synchronous TPU network",
    "Train, select, evaluate and export",
]
book = nb.v4.new_notebook(
    metadata={
        "kernelspec": {
            "name": "python3",
            "display_name": "Python 3",
            "language": "python",
        }
    }
)
book.cells.append(
    nb.v4.new_markdown_cell(
        """# PawImpact · TPU proxy study

Private offline Kaggle run. Attach the AI Fur Good competition, select TPU v5e-8 and leave internet off. Do not publish raw data or generated weights. This notebook requires competition access. No production site or real donation history is used.

Three supervised tasks compare fixed constant, single-modality and fusion predictors. Rows are connected by shared rescuer or duplicated first-photo fingerprints before a deterministic 70/15/15 group split. Separate datasets never share learned features. Metadata for adoption excludes outcome, personal names and identifiers. Species retrieval excludes structured profile fields. First-photo fingerprints can miss other views. Scores are not donation forecasts, welfare judgments or medical predictions.

Validation chooses the epoch and model. The report compares test log loss or RMSE against a training-only constant with 1,000 paired group resamples. Negative differences favor the model. Model selection never changes campaign eligibility. CPU handles transforms and local scoring. Fitting requires TPU. Outputs remain in the private working directory.

Script SHA256 `"""
        + hashlib.sha256(code.encode()).hexdigest()
        + "`"
    )
)
if gpu:
    book.cells[0].source = (
        book.cells[0].source.replace("TPU v5e-8", "GPU T4").replace("TPU", "GPU")
    )
for title, part in zip(titles, parts, strict=True):
    book.cells.extend(
        [nb.v4.new_markdown_cell("## " + title), nb.v4.new_code_cell(part.strip())]
    )
book.cells.append(
    nb.v4.new_code_cell("""report = json.loads(Path("report.json").read_text())
for task in ["adoption","attention","species"]:
    result = report[task]
    print(task, result["sizes"], "selected", result["selected"])
    for name, record in result["models"].items():
        print(name, record["test"])
    print("Best network minus constant, 95% interval", result["difference_ci"])""")
)
for i, cell in enumerate(book.cells):
    cell.id = f"pawimpact-{i}"
    if cell.cell_type == "code":
        compile(cell.source, f"cell-{i}", "exec")
nb.validate(book)
path = Path(f"ml/{accelerator}-study.ipynb")
if "--build" in sys.argv:
    nb.write(book, path)
assert nb.read(path, as_version=4) == book, "Run python scripts/tpu_bundle.py --build"
