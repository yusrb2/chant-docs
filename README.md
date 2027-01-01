# chant-docs

Static bilingual (Bahasa Indonesia / English) manual and beginner-friendly guide for `chant-lang` (`.chs`, v1.1.0).

## Structure

- `index.html` & `404.html` — Landing page and search-enabled 404 page.
- `id/` & `en/` — 21 mirrored chapters (plus index pages) moving step by step from fundamentals to C99 interop, diagnostics, stdlib reference, and a full CLI project.
- `examples/` — Standalone `.chs` files checked with `chant check --strict` and `chant test`:
  - `examples/guards_and_errors.chs` — Flat guards, `Option<NUMBER>`, and `to number ... or return None`.
  - `examples/oop_token.chs` — `record` with `priv` fields, `impl`, `Self`, and `mut self`.
  - `examples/taint_safe_exec.chs` — `arg`, `capture exec [...]`, and compile-time taint tracking.
  - `examples/ledger.chs` — Complete Expense Ledger CLI combining enums, contracts, `impl`, and tests.
- `assets/` — Lightweight stylesheet (`chant.css`) and zero-dependency client script (`chant.js`) kept strictly under `15360 B` combined.
- `scripts/` — `build_docs.py`, `doctest.py`, and `verify-docs.sh`.

## Local Preview & Verification

```bash
python3 scripts/build_docs.py
REQUIRE_CHANT=1 CHANT_BIN=/home/yusrTix/Projects/chant-lang/target/debug/chant bash scripts/verify-docs.sh
python3 -m http.server 8080
```
