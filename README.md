# chant-docs

Static bilingual (Bahasa Indonesia / English) programming handbook and technical manual for `chant-lang` (`.chs`, v1.1.0).

## Structure

- `index.html` & `404.html` — Warm editorial landing page and search-enabled 404 page.
- `id/` & `en/` — 16 mirrored progressive chapters (plus curriculum index pages) taking readers from absolute programming fundamentals to C99 systems engineering, grounded in cognitive psychology and neuroscience.
- `assets/` — Warm Academic Editorial stylesheet (`chant.css`) and zero-dependency client script (`chant.js`, including updated `.chs` syntax highlighting, reading progress bar, and instant search).
- `scripts/` — `build_docs.py`, `doctest.py`, and `verify-docs.sh`.

## Local Preview & Verification

```bash
REQUIRE_CHANT=1 CHANT_BIN=/home/yusrTix/Projects/chant-lang/target/debug/chant bash scripts/verify-docs.sh
python3 -m http.server 8080
```
