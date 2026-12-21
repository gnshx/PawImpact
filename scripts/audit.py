"""Run locally after downloading the two Kaggle training tables. Never print row values."""

import csv
import hashlib
from pathlib import Path

for path in sorted(Path("artifacts").glob("petfinder-*/**/train.csv")):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    print(path, hashlib.sha256(path.read_bytes()).hexdigest(), len(rows), len(rows[0]))
    for key in rows[0]:
        print(
            key,
            "blank",
            sum(not row[key].strip() for row in rows),
            "distinct",
            len({row[key] for row in rows}),
        )
