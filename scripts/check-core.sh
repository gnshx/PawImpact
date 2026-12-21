set -eu
uv run --locked ruff check apps/api ml/*.py scripts
uv run --locked python -m pytest apps/api/test_policy.py -q
uv run --locked python scripts/notebook.py
