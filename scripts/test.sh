set -eu
export PAW_DATABASE=local
uv run --env-file .env --locked python -m pytest -q apps/api
