# Exercise a snapshot of the index in an isolated, disposable Compose project.
set -eu
umask 077
checkdir=$(mktemp -d)
export COMPOSE_PROJECT_NAME="pawcheck$$"
git checkout-index --all --prefix="$checkdir/"
cd "$checkdir"
trap 'cd "$checkdir"; docker compose down --volumes; cd /; python3 -c "import shutil,sys;shutil.rmtree(sys.argv[1])" "$checkdir"' EXIT
echo POSTGRES_PASSWORD=$(openssl rand -hex 24) > .env
echo PAW_PORT=55448 >> .env
docker compose up -d --wait
bash scripts/migrate.sh
uv sync --locked
bash scripts/test.sh
cd apps/web
npm ci --prefer-offline --no-audit
npm run build
cd ../..
