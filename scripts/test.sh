set -eu
uv run --env-file .env --locked python -m pytest -q apps/api
