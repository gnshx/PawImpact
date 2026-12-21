#!/usr/bin/env bash
set -euo pipefail
umask 077
mkdir -p artifacts/stage
file=artifacts/stage/.env
if [[ ! -s "$file" ]]; then
  printf 'POSTGRES_PASSWORD=%s\nPAW_PORT=55447\n' "$(openssl rand -hex 24)" > "$file"
fi
export COMPOSE_PROJECT_NAME=pawimpactstage
export PAW_PORT=55447
export POSTGRES_PASSWORD=$(sed -n 's/^POSTGRES_PASSWORD=//p' "$file")
docker compose up -d --wait
bash scripts/migrate.sh
unset POSTGRES_PASSWORD
uv sync --locked
export PAW_API_PORT=8211
(cd apps/web && npm run build)
POSTGRES_PASSWORD=$(sed -n 's/^POSTGRES_PASSWORD=//p' "$file") .venv/bin/uvicorn apps.api.server:app --port 8211 --no-access-log &
api=$!
(cd apps/web && exec node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3211) &
web=$!
trap 'kill "$api" "$web" 2>/dev/null || true' EXIT
wait -n "$api" "$web"
