#!/usr/bin/env bash
# Downloads Unipile's v2 docs (the parts this project uses) into docs/unipile/,
# so they can be committed and used to update closer/linkedin.py.
#   bash scripts/fetch_unipile_docs.sh
set -uo pipefail
cd "$(dirname "$0")/.."
OUT=docs/unipile
BASE=https://developer.unipile.com/v2.0
mkdir -p "$OUT"

echo "Downloading the docs index..."
if ! curl -fsSL "$BASE/llms.txt" -o "$OUT/llms.txt"; then
  echo "Could not download $BASE/llms.txt - check your internet connection."; exit 1
fi
curl -fsSL "$BASE/llms-full.txt" -o "$OUT/llms-full.txt" 2>/dev/null || rm -f "$OUT/llms-full.txt"

grep -oE 'https://developer\.unipile\.com/v2\.0/[^ )>"]+' "$OUT/llms.txt" | sort -u > "$OUT/_all_urls.txt"
grep -iE 'linkedin|account|hosted|auth|webhook|chat|messag|user|post|invit|search|relation|comment|reaction|attendee|error|pagination|limit' \
  "$OUT/_all_urls.txt" > "$OUT/_wanted_urls.txt" || true

n=0
while read -r url; do
  name=$(echo "$url" | sed -E 's#https://developer\.unipile\.com/v2\.0/##; s#\.md$##; s#[^A-Za-z0-9._-]#_#g').md
  # ReadMe docs give a Markdown version when ".md" is added to the page address
  if [[ "$url" != *.md ]] && curl -fsSL "$url.md" -o "$OUT/$name" 2>/dev/null; then
    n=$((n+1))
  elif curl -fsSL "$url" -o "$OUT/$name" 2>/dev/null; then
    n=$((n+1))
  else
    echo "  skipped: $url"
  fi
  sleep 0.2
done < "$OUT/_wanted_urls.txt"

echo
echo "Saved $n pages in $OUT ($(du -sh "$OUT" | cut -f1))."
echo "Now run:"
echo "  git add docs/unipile && git commit -m \"Add Unipile v2 docs\" && git push"
