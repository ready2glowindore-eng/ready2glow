#!/bin/sh
# Preview the site with every scheduled page released, without changing the real site.
#   sh tools/preview.sh              all pages        sh tools/preview.sh 2027-01-08   as it will look on that day
cd "$(dirname "$0")/.." || exit 1
OUT="${TMPDIR:-/tmp}/ready2glow-preview"
rm -rf "$OUT" && mkdir -p "$OUT" && cp -r . "$OUT" && rm -rf "$OUT/.git" && cd "$OUT" || exit 1
R2G_DATE="${1:-2099-01-01}" python3 tools/build_pages.py | tail -2
echo "Open http://localhost:8080 (press Ctrl+C to stop)"
python3 -m http.server 8080 --bind 127.0.0.1
