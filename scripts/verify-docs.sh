#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

CSS_BYTES=$(wc -c < assets/chant.css)
JS_BYTES=$(wc -c < assets/chant.js)
TOTAL_BYTES=$((CSS_BYTES + JS_BYTES))
BUDGET=15360

echo "Asset budget: chant.css=${CSS_BYTES} B, chant.js=${JS_BYTES} B, total=${TOTAL_BYTES} B (limit=${BUDGET} B)"
if [ "$TOTAL_BYTES" -gt "$BUDGET" ]; then
  echo "ERROR: CSS + JS size (${TOTAL_BYTES} B) exceeds ${BUDGET} B budget" >&2
  exit 1
fi

python3 scripts/build_docs.py --check
python3 scripts/doctest.py
