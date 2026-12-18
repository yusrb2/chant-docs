# chant-docs

Static bilingual (English / Bahasa Indonesia) technical documentation website for `chant-lang` (`.chs`).

## Structure

- `index.html` — Language selector landing page.
- `en/` — Technical English documentation (35 pages across 8 sections).
- `id/` — Bahasa Indonesia documentation (1:1 mirror of `en/`).
- `assets/` — Flat monochrome CSS (`style.css`) and zero-dependency vanilla JS (`app.js`).
- `.github/workflows/pages.yml` — GitHub Actions workflow for deploying to GitHub Pages on push to `main`.

## Local Preview

Serve the repository root with any static HTTP server using relative paths:

```bash
python3 -m http.server 8080
```

Then open `http://localhost:8080/` in a browser.
