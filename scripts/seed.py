"""Start a new private exercise with one synthetic draft. Never print role keys."""

import json
import os
from pathlib import Path

import httpx

fixture = json.loads(Path("fixtures/synthetic/case.json").read_text())
assert fixture["source"] == "synthetic"
with httpx.Client(base_url="http://127.0.0.1:8210/v1/", trust_env=False) as client:
    tokens = client.post("demo").raise_for_status().json()
    draft = {
        k: fixture[k] for k in ("goal", "animal", "purpose", "species", "evidence")
    }
    result = client.post(
        "shelter/campaigns",
        headers={"Authorization": "Bearer " + tokens["shelter"]},
        json=draft,
    ).raise_for_status()
    directory = Path("artifacts")
    directory.mkdir(exist_ok=True)
    target = directory / (result.json()["id"] + ".json")
    with os.fdopen(
        os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as file:
        json.dump(tokens, file)
    print("Private exercise keys saved under", target)
