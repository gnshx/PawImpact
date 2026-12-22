# Staging runbook
Isolated loopback only. Install the locked frontend with npm ci in apps/web. Run bash scripts/stage.sh from the root in a private shell. This creates a separate Compose project pawimpactstage on 55447, uses artifacts/stage/.env, applies forward migrations and serves a production build on 3211 with API 8211. Keep these ports private. Check /health/live and /health/ready on the API, then run PAW_WEB_PORT=3211 npm test in apps/web. Run uv run python scripts/load.py from root on synthetic staging only. It creates 100 cases and submits synthetic events. Avoid overlapping runs. Allow the rolling quota to clear before repeating. Stop with Ctrl+C and docker compose --env-file artifacts/stage/.env -p pawimpactstage stop.

## Recovery
Pause writes before backup verification. Run bash scripts/restore-drill.sh. This retains a private custom-format dump in artifacts/stage and restores to a new temporary database. It compares campaign, payment and sponsor totals, discrepancy counts, refunds, moderation counts and the ordered journal digest. It drops only the new drill database. Keep dumps private. On mismatch keep both evidence logs and the dump, stop release, check for concurrent writes and repeat offline. Never replace a running database. For disaster recovery restore into a fresh database using pg_restore --exit-on-error --no-owner, invalidate actor sessions and recheck discrepancies before a controlled switch. Store encrypted off-host backups and verify retention and recovery objectives before hosting. No automatic production backup schedule.
For code rollback stop the processes, preserve the volume, check out a known compatible commit separately, verify against a restored copy, then switch only after a rehearsal. Migration scripts are forward-only. A prior build that ignores refunds or paused cases is incompatible. Disable contributions until journal checks agree. B2 is compiled in and requires no model file. Regenerate and verify manifest and notebook after any policy change. Never serve an unverified replacement.

## Security and integration boundary
One tester controls every synthetic actor. No personal records or real money. Do not expose the API, Next proxy or database on public interfaces. Before multi-user deployment require durable identity and membership, MFA for reviewers, TLS, distributed quotas, isolated credentials, redacted monitoring, retention and consent controls. Current process-local quotas reset on restart. No external connections to partners. No public callback handler. Synthetic provider identity is local and confirmation IDs equal intent IDs.

Authorized future partner clients would map external case IDs to scoped internal IDs in a separate import table. Verify organization and evidence rights before writing any draft. A review decision is always required. A partner-facing read adapter may expose only approved summary fields from GET /v1/campaigns and GET /v1/campaigns/{id}. Room bearer keys are unsuitable as partner credentials. Use dedicated scoped auth, revocation and quotas. Financial integrations require separately authorized hosted checkout and verified events, audit and reconciliation with external settlement records. Use OpenAPI at /openapi.json for the current sandbox contract only.

## Local operator workflow
The API lifespan starts an in-process worker. On startup and once a minute it copies up to 500 unprocessed events, refunds and simulated returns to the append-only activity log. A unique intent and outcome pair makes redelivery safe. Review shows the most recent 100 entries including immediate campaign decisions. Reopen Review to refresh.

The first worker tick on each UTC day records a cumulative database snapshot in daily_checks. It counts provider events and postings, sums net restricted funds and consumed sponsor commitments in sen, counts open issues and logs a warning on flags. Check service logs for worker failures. It retries after one minute. There is no external paging or backfill for days the service was offline.

Run the following in the staging database for an operator check.

```sql
select * from daily_checks order by day desc limit 7;
select issue,count(*) from open_issues group by issue;
```

Review also queries open issues live within the current exercise. For a late, unposted event, verify the reference and record a reason for the synthetic return. No funds move. The original event stays in discrepancies. A separate immutable return removes only the associated manual review from open_issues. Ledger inconsistencies and conflicting provider payloads remain visible for investigation. Freeze the exercise and investigate those discrepancies before continuing. Use the refund control on a confirmed receipt for a compensating reversal.

Quiesce the API including the worker for a restore drill. The comparison includes activity and return counts, share counts, daily snapshot counts and a digest of the stored image bytes. Treat the database and its backups as confidential even in the sandbox.

## Temporary Linux user services
For a previously built developer setup on a systemd workstation with an existing .env and migrated database, these commands keep the loopback app available independently of an editor shell. They create transient user services. Run from the project root with ports 8210 and 3210 free.

```sh
systemd-run --user --collect --unit=pawimpact-api -p WorkingDirectory="$PWD" -p EnvironmentFile="$PWD/.env" "$PWD/.venv/bin/uvicorn" apps.api.server:app --host 127.0.0.1 --port 8210 --no-access-log
systemd-run --user --collect --unit=pawimpact-web -p WorkingDirectory="$PWD/apps/web" "$(command -v node)" node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3210
systemctl --user is-active pawimpact-api pawimpact-web
```

Stop before rebuilding with `systemctl --user stop pawimpact-web pawimpact-api`. The database has a separate lifecycle. Run `docker compose stop` in this checkout when finished.
