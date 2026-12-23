"""Create a private bot pilot. Invitation codes never go to stdout."""

import json
import os
from pathlib import Path

from apps.api.accounts import provision
from apps.api.database import connect

if __name__ == "__main__":
    os.umask(0o077)
    folder = Path("artifacts/invitations")
    folder.mkdir(exist_ok=True, parents=True)
    with connect() as db:
        workspace = provision(db)
        path = folder / (workspace["room"] + ".json")
        with path.open("x") as f:
            json.dump(workspace, f)
    print(path)
