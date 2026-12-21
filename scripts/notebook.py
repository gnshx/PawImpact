"""Build portable notebook from exact runtime code or check parity and execute."""

import json
import sys
from hashlib import sha256
from pathlib import Path

import nbformat as nb
from nbclient import NotebookClient

path = Path("ml/allocation.ipynb")
policy = Path("apps/api/policy.py").read_text()
study = (
    Path("ml/experiment.py")
    .read_text()
    .replace("from apps.api.policy import award, rank", "")
)
validation = "\n".join(
    line
    for line in Path("ml/validation.py").read_text().splitlines()
    if not line.startswith(("from apps.api.", "from ml."))
)
source = policy + "\n" + study + "\n" + validation
digest = sha256(source.encode()).hexdigest()
manifest = {
    "source_sha256": digest,
    "policy_sha256": sha256(policy.encode()).hexdigest(),
    "version": "B2-v1",
    "provenance": "synthetic",
    "allocation_seed": 21,
    "validation_seeds": {"allocation": 212, "bootstrap": 420, "diversity": 71},
    "ranking_seeds": [31, 47],
    "queries_per_split": 100,
    "candidates_per_query": 25,
    "features": ["id", "species", "goal", "raised", "age_days"],
}
target = Path("ml/manifest.json")
if "--build" in sys.argv:
    target.write_text(json.dumps(manifest, indent=2) + "\n")
    book = nb.v4.new_notebook(
        cells=[
            nb.v4.new_markdown_cell(
                "# PawImpact · synthetic allocation study\nPython 3.12+, standard library. No personal data or training. Seed 21, 200 paired trials of 50 independent requests. Compare utilization and coverage under a 15,000 sen budget and 1,000 sen cap. Gap is measured after direct funding. Larger grant-weighted gaps indicate targeting, not welfare or conversion. Uniform independent draws ignore repeat donors and selection. Ranking checks use disjoint synthetic query and candidate IDs with independent random seeds 31 and 47. Compare newest, largest remaining gap and fixed B2 on identical 25-item pools per query. Top-five preference and need shares measure mechanical behavior only. Uniform species, age and funding draws do not represent real shelters. No learning or tuning. Independent validation compares capped max-min allocation with arrival order at three budgets. 100 paired draws per budget. Report coverage at 100 sen, concentration (HHI, zero sentinel for no spend) and a paired 2,000-resample bootstrap. Seed 71 diagnoses top-five species diversity. These are hypothetical constraints and quantities. Neither variant is automatically promoted.\n\nSource SHA256 "
                + digest
            ),
            nb.v4.new_code_cell(source),
        ]
    )
    nb.write(book, path)
assert json.loads(target.read_text()) == manifest
book = nb.read(path, as_version=4)
assert book.cells[1].source == source and digest in book.cells[0].source
NotebookClient(book, kernel_name="python3").execute()
for output in book.cells[1].outputs:
    print(output.text)
