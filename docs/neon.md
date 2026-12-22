# Neon connection for the PawImpact API

Only the Python API uses database credentials. The optional offline walkthrough stores fictional cases in the current tab. The hosted API uses a separate restricted role and schema described in [the runbook](public-demo.md). Keep credentials in the local ignored environment file. Never add a public client prefix to the URLs.

The API defaults to local PostgreSQL. The database selector accepts only `local` and `neon`. The API test script forces local mode even in a linked checkout. Keep POSTGRES_PASSWORD for the Docker database. Neon mode uses DATABASE_URL and verifies the TLS certificate against the host system trust store. The migration runner prefers DATABASE_URL_UNPOOLED if available.

After linking the desired Neon project from the repository root, apply the schema with the following command. Verify the target branch before making changes.

```sh
PAW_DATABASE=neon uv run --locked --env-file .env python -m apps.api.database
```

The migration runner locks one transaction, creates the pawimpact schema if absent and applies only unseen migrations. It refuses unexpected or edited history. A failed migration rolls back the transaction. Keep previously applied SQL unchanged and add new numbered files. The default public schema and the Docker data are separate. No existing exercise or research data is copied.

To run an isolated API smoke test after migration, use a free loopback port. This example disables background reconciliation for the brief test so it does not keep idle compute running.

```sh
PAW_DATABASE=neon uv run --locked --env-file .env uvicorn apps.api.server:app --host 127.0.0.1 --port 8212 --lifespan off --no-access-log
```

Check /health/ready and stop the smoke server after verification. Normal API startup runs a worker every minute, which can keep remote compute active. Leave the long-running local service on Docker during development. Before hosting a shared API, provide isolated credentials, actual authentication, rate limits and a retention policy. Linking the database does not publish the API.

## Local configuration and verification

The root npm packages support the Neon CLI configuration. Use npm ci at the repository root for those packages. The web client still has its own install in apps/web. The PostgreSQL scaffold in neon.ts is a starter configuration. It does not reflect a live inventory of optional Neon services. Never apply a service plan until the account and proposed changes have been checked.

The CLI context, Codex MCP settings and environment credentials stay outside Git. A CLI context can be pinned locally without Neon console authentication. In that case use the database-reported project and branch IDs to verify the endpoint. Organization membership still requires separate console authorization. After trusting this project and restarting Codex, authorize the project-scoped MCP connection through Neon OAuth when prompted.

Both pooled and direct connections were verified over TLS. The isolated migration applied ten SQL files, then zero on replay. Four roles were exercised in a rolled-back transaction. The ready endpoint returned HTTP 200 against Neon. The local API suite passed 35 tests against Docker. No existing data was imported.
