#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
dest="$root/artifacts/host"
mkdir -p "$dest/api" "$dest/apps/api"
work=$(mktemp -d "${RUNNER_TEMP:-/dev/shm}"/paw-build-XXXXXX)
trap 'rm -rf "$work"' EXIT
cd apps/web
cp -r app public package.json package-lock.json next.config.mjs tsconfig.json "$work/"
ln -s "$PWD/node_modules" "$work/node_modules"
(cd "$work" && PAW_EXPORT=1 node node_modules/next/dist/bin/next build --webpack)
test -s "$work/.next-browser/index.html"
rm -rf "$dest/site"
mv "$work/.next-browser" "$dest/site"
cd "$root"
cp deploy/index.py "$dest/api/"
cp deploy/requirements.txt deploy/vercel.json "$dest/"
for src in apps/api/*.py; do
  case "$src" in */test_*) continue;; esac
  cp "$src" "$dest/apps/api/"
done
touch "$dest/apps/__init__.py" "$dest/apps/api/__init__.py"
printf '.env*\n.git*\n**/__pycache__\n' > "$dest/.vercelignore"
python3 scripts/host_policy.py
python3 scripts/prepare_semantic.py
mkdir -p "$dest/apps/api/potion"
cp artifacts/potion/{vocab.txt,model.safetensors} "$dest/apps/api/potion/"
cp docs/model2vec-LICENSE.txt "$dest/apps/api/potion/LICENSE.txt"
