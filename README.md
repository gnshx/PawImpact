# PawImpact
Independent animal welfare fundraising sandbox. Synthetic cases only. No partner integration, disbursements or live payments.

[Blueprint](docs/00-START-HERE.md) · [Decisions and delivery gates](docs/discovery.md)

Use short topic branches and reviewed merges to main after bootstrap. MIT proposed for original code pending owner approval. No license granted for competition data or third-party assets.

## Local setup
Use Python 3.13, uv, Docker Compose and Node 24+. Run from this directory in a fresh clone.

```sh
echo POSTGRES_PASSWORD=$(openssl rand -hex 24) > .env
docker compose up -d --wait
bash scripts/migrate.sh
uv sync --locked
bash scripts/check-core.sh
bash scripts/test.sh
uv run --env-file .env uvicorn apps.api.server:app --port 8210
```

OpenAPI lives at http://127.0.0.1:8210/docs. Only bind to loopback. Each POST /v1/demo creates one synthetic exercise with four independent bearer tokens, valid 24 hours. Access to published content also requires an exercise token. Only the shelter and reviewing actor can see the estimate. Never input personal information. Data persists in the local Docker volume after expiry.
