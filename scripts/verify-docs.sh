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

python3 - <<'PY'
import re
from pathlib import Path

root = Path(".")
banned = [
    "delve", "tapestry", "leverage", "empower", "seamless", "seamlessly",
    "effortlessly", "unlock", "unleash", "game-changer", "cutting-edge",
    "robust", "comprehensive", "streamline", "elevate", "harness", "journey",
    "landscape", "pivotal", "underscore", "foster", "realm", "embark",
    "supercharge", "blazingly fast", "modern developers", "welcome to the world of",
    "in this guide", "conclusion", "key takeaways"
]
pat = re.compile(r"\b(" + "|".join(re.escape(w) for w in banned) + r")\b", re.I)
files = sorted(list(root.glob("*.html")) + list(root.glob("en/**/*.html")) + list(root.glob("id/**/*.html")) + [root / "README.md"])
bad = []
for f in files:
    txt = f.read_text(encoding="utf-8")
    for m in pat.finditer(txt):
        bad.append(f"{f}: banned term {m.group(0)!r}")
    for ch in txt:
        if ord(ch) > 0x2600:
            bad.append(f"{f}: high-unicode/emoji U+{ord(ch):04X}")
if bad:
    print("Editorial hygiene FAILED:\n  " + "\n  ".join(bad))
    raise SystemExit(1)
print(f"Editorial hygiene OK: {len(files)} files checked, 0 banned terms, 0 emojis.")
PY

python3 scripts/build_docs.py --check
python3 scripts/doctest.py

CHANT_EXEC="${CHANT_BIN:-$(command -v chant || true)}"
if [ -n "$CHANT_EXEC" ] && [ -d examples ]; then
  for ex in examples/*.chs; do
    [ -f "$ex" ] || continue
    "$CHANT_EXEC" check --strict "$ex"
    "$CHANT_EXEC" test "$ex"
  done
  python3 - <<'PY'
from pathlib import Path
html_text = "\n".join(
    p.read_text(encoding="utf-8")
    for p in list(Path("id").glob("*.html")) + list(Path("en").glob("*.html"))
) + Path("README.md").read_text(encoding="utf-8")
orphans = [str(p) for p in sorted(Path("examples").glob("*.chs")) if p.name not in html_text]
if orphans:
    print("Orphan examples not linked in docs:\n  " + "\n  ".join(orphans))
    raise SystemExit(1)
PY
  echo "Examples check OK."
fi
