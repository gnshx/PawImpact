#!/usr/bin/env bash
# Isolated staging only. Quiesce writes during comparison.
set -euo pipefail
umask 077
export COMPOSE_PROJECT_NAME=pawimpactstage
export PAW_PORT=55447
export POSTGRES_PASSWORD=$(sed -n 's/^POSTGRES_PASSWORD=//p' artifacts/stage/.env)
database() { docker compose exec -T db "$@"; }
snapshot=$(mktemp artifacts/stage/backup-XXXXXXXX.dump)
database pg_dump -U paw -Fc paw > "$snapshot"
testdb="drill_$$"
database createdb -U paw "$testdb"
trap 'database dropdb -U paw "$testdb"' EXIT
database pg_restore --exit-on-error --no-owner -U paw -d "$testdb" < "$snapshot"
summary() {
  database psql -XAt -v ON_ERROR_STOP=1 -U paw -d "$1" <<'SQL'
select count(*),sum(goal),sum(raised) from campaigns;
select count(*),sum(amount) from intents;
select count(*),sum(budget),sum(available) from funds;
select count(*),sum(abs(sen)),sum(sen) from journal;
select count(*) from discrepancies;
select count(*) from refunds;
select count(*) from resolutions;
select count(*) from open_issues;
select count(*) from simulated_returns;
select count(*) from daily_checks;
select count(*) from activity_log;
select count(*),sum(octet_length(data)),encode(sha256(convert_to(string_agg(encode(sha256(data),'hex'),',' order by campaign),'UTF8')),'hex') from pictures;
select count(*),count(revoked) from shares;
select encode(sha256(convert_to(string_agg(row_to_json(j)::text,',' order by intent,kind,account),'UTF8')),'hex') from journal j;
SQL
}
source_stats=$(summary paw)
restored_stats=$(summary "$testdb")
test "$source_stats" = "$restored_stats"
printf '%s\n' "$source_stats"
sha256sum "$snapshot"
