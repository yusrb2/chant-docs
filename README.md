# chant-docs

Static bilingual (English / Bahasa Indonesia) technical documentation website for `chant-lang` (`.chs`).

## Structure

- `index.html` & `404.html` — Entry landing page and search-enabled 404 fallback.
- `en/` & `id/` — 25 mirrored sequential chapters organized into Parts I–V (50 chapter pages + 2 language landing pages).
- `assets/` — Swiss Technical Ink + Cobalt stylesheet (`chant.css`) and zero-dependency client script (`chant.js`, including custom `.chs` syntax tokenizer and search).
- `scripts/` — `build_docs.py` (page normalizer, TOC/search-index/sitemap builder, link/anchor validator), `doctest.py`, and `verify-docs.sh`.
- `.github/workflows/deploy.yml` — Automated verification and GitHub Pages deployment.

## Local Preview & Verification

```bash
bash scripts/verify-docs.sh
python3 -m http.server 8080
```
