#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
dest="$root/artifacts/vercel"
mkdir -p "$dest"
work=$(mktemp -d "$root/artifacts/build-XXXXXX")
trap 'rm -rf "$work"' EXIT
cd apps/web
cp -r app package.json package-lock.json next.config.mjs tsconfig.json "$work/"
ln -s "$PWD/node_modules" "$work/node_modules"
(cd "$work" && NEXT_PUBLIC_BROWSER_DEMO=1 npm run build)
test -s "$work/.next-browser/index.html"
rm -rf "$dest/site"
mv "$work/.next-browser" "$dest/site"
cp browser-vercel.json "$dest/vercel.json"
printf '.env*\n.git*\n' > "$dest/.vercelignore"
