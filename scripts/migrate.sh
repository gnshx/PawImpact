set -eu
for file in apps/api/migrations/*.sql; do
  docker compose exec -T db psql -U paw -v ON_ERROR_STOP=1 -1 < "$file"
done
