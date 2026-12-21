"""Build portable notebook from exact runtime code or check parity and execute."""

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
source = policy + "\n" + study
digest = sha256(source.encode()).hexdigest()
if "--build" in sys.argv:
    book = nb.v4.new_notebook(
        cells=[
            nb.v4.new_markdown_cell(
                "# PawImpact · synthetic allocation study\nPython 3.12+, standard library. No personal data or training. Seed 21, 200 paired trials of 50 independent requests. Compare utilization and coverage under a 15,000 sen budget and 1,000 sen cap. Gap is measured after direct funding. Larger grant-weighted gaps indicate targeting, not welfare or conversion. Uniform independent draws ignore repeat donors and selection. No holdout needed for fixed policy checks.\n\nSource SHA256 "
                + digest
            ),
            nb.v4.new_code_cell(source),
        ]
    )
    nb.write(book, path)
book = nb.read(path, as_version=4)
assert book.cells[1].source == source and digest in book.cells[0].source
NotebookClient(book, kernel_name="python3").execute()
print(book.cells[1].outputs[0].text)
