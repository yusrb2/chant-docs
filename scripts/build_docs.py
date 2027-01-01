#!/usr/bin/env python3
"""Static documentation normalizer, flat indexer, sitemap generator, and validator."""

from html import escape, unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://yusrb2.github.io/chant-docs"
GITHUB_EDIT_BASE = "https://github.com/yusrb2/chant-docs/edit/main"
VERSION = "v1.1.0"

THEME_INIT_JS = (
    '<script>(function(){try{var t=localStorage.getItem("chant-docs-theme");'
    'if(t==="dark"||(!t&&window.matchMedia&&window.matchMedia("(prefers-color-scheme:dark)").matches))'
    'document.documentElement.setAttribute("data-theme","dark");}catch(_){}})();</script>'
)

DOCS = [
    ("01-getting-started.html", "01. What Is Programming & Chant", "01. Mengenal Pemrograman & Chant"),
    ("02-install-and-first-program.html", "02. Install & First Program", "02. Instalasi & Program Pertama"),
    ("03-syntax-and-visual-roles.html", "03. Syntax & Visual Role Encoding", "03. Aturan Tulis & Identitas Visual"),
    ("04-variables-imm-mut-const.html", "04. Variables: imm, mut & const", "04. Variabel: imm, mut & const"),
    ("05-types-numbers-and-text.html", "05. Data Types, Numbers & Text", "05. Tipe Data, Angka & Teks"),
    ("06-control-flow-guards-loops.html", "06. Decisions, Guards & Loops", "06. Keputusan, Guard & Perulangan"),
    ("07-tasks-ufcs-and-pipes.html", "07. Tasks, UFCS & Pipelines", "07. Fungsi (task), UFCS & Pipa |>"),
    ("08-collections-slices-arrays.html", "08. Lists, Maps, Slices & Arrays", "08. Koleksi, Slice & Array Stack"),
    ("09-tuples-records-and-enums.html", "09. Tuples, Records & Enums", "09. Tuple, Record & Enum"),
    ("10-value-oop-impl-and-priv.html", "10. Value-Oriented OOP (impl & priv)", "10. OOP di Chant (impl & priv)"),
    ("11-errors-option-result-defer.html", "11. Errors, Option, Result & defer", "11. Error, Option, Result & defer"),
    ("12-taint-and-system-automation.html", "12. Taint Safety & Automation", "12. Keamanan Taint & Otomasi Sistem"),
    ("13-modules-testing-and-tooling.html", "13. Modules, Testing & Tooling", "13. Modul, Pengujian & Verifikasi"),
    ("14-ffi-pointers-and-concurrency.html", "14. C FFI, Pointers & Threads", "14. FFI C, Pointer & Konkurensi"),
    ("15-memory-c99-and-performance.html", "15. Memory, C99 & Performance", "15. Memori, Lowering C99 & Performa"),
    ("16-reference-diagnostics-cli.html", "16. Quick Reference, CLI & Errors", "16. Referensi Cepat, CLI & Diagnostik"),
    ("17-error-guide.html", "17. Error Guide (Wrong vs Right)", "17. Panduan Error (Salah vs Benar)"),
    ("18-stdlib-reference.html", "18. Standard Library Reference", "18. Referensi Pustaka Standar"),
    ("19-rosetta-and-project.html", "19. Rosetta Stone & CLI Project", "19. Padanan Bahasa & Proyek CLI"),
    ("20-glossary.html", "20. Technical Glossary", "20. Glosarium Teknis"),
    ("21-changelog-and-stability.html", "21. Release Status & Changelog", "21. Status Rilis & Changelog"),
]


class HtmlInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.headings: list[tuple[int, str, str]] = []
        self._cur_h: int | None = None
        self._cur_id: str = ""
        self._h_buf: list[str] = []
        self._in_article = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        amap = dict(attrs)
        if amap.get("id"):
            self.ids.add(amap["id"])
        if tag == "a" and amap.get("href"):
            self.links.append(amap["href"])
        if tag == "article":
            self._in_article = True
        if self._in_article and tag in ("h2", "h3"):
            self._cur_h = int(tag[1])
            self._cur_id = amap.get("id") or ""
            self._h_buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "article":
            self._in_article = False
        if self._cur_h is not None and tag == f"h{self._cur_h}":
            txt = re.sub(r"\s+", " ", "".join(self._h_buf)).strip()
            self.headings.append((self._cur_h, self._cur_id, txt))
            self._cur_h = None

    def handle_data(self, data: str) -> None:
        if self._cur_h is not None:
            self._h_buf.append(data)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"


def ensure_heading_ids(article_html: str) -> tuple[str, list[tuple[int, str, str]]]:
    used: set[str] = set()
    headings: list[tuple[int, str, str]] = []

    def repl(m: re.Match[str]) -> str:
        lvl = int(m.group(1))
        attrs = m.group(2) or ""
        inner = m.group(3)
        plain = re.sub(r"<[^>]+>", "", unescape(inner))
        plain = re.sub(r"\s+", " ", plain).strip()
        id_m = re.search(r'\bid="([^"]+)"', attrs)
        hid = id_m.group(1) if id_m else slugify(plain)
        base = hid
        k = 2
        while hid in used:
            hid = f"{base}-{k}"
            k += 1
        used.add(hid)
        headings.append((lvl, hid, plain))
        return m.group(0) if id_m else f'<h{lvl}{attrs} id="{hid}">{inner}</h{lvl}>'

    updated = re.sub(r"<h([23])([^>]*)>(.*?)</h\1>", repl, article_html, flags=re.DOTALL)
    return updated, headings


def render_page(
    lang: str,
    rel: str,
    title: str,
    description: str,
    article_html: str,
    prev_item: tuple[str, str] | None,
    next_item: tuple[str, str] | None,
) -> str:
    article_html, headings = ensure_heading_ids(article_html)
    root_pfx = "../"
    other_lang = "id" if lang == "en" else "en"
    other_label = "ID" if lang == "en" else "EN"
    cur_label = "EN" if lang == "en" else "ID"
    canonical = f"{BASE_URL}/{lang}/{rel}"
    edit_url = f"{GITHUB_EDIT_BASE}/{lang}/{rel}"
    page_title = f"{title} — Chant Documentation"
    desc_esc = escape(description, quote=True)
    title_esc = escape(page_title, quote=True)

    overview_lbl = "00. Curriculum Index" if lang == "en" else "00. Peta Belajar"
    ov_cls = ' class="active" aria-current="page"' if rel == "index.html" else ""
    sb_lines = [
        '<aside class="sidebar" aria-label="Documentation index">',
        '<ul class="nav-list">',
        f'<li><a href="index.html"{ov_cls}>{escape(overview_lbl)}</a></li>',
    ]
    for item_rel, t_en, t_id in DOCS:
        t_lbl = t_en if lang == "en" else t_id
        cls = ' class="active" aria-current="page"' if item_rel == rel else ""
        sb_lines.append(f'<li><a href="{item_rel}"{cls}>{escape(t_lbl)}</a></li>')
    sb_lines.append("</ul></aside>")
    sidebar_html = "\n".join(sb_lines)

    toc_title = "On This Page" if lang == "en" else "Di Halaman Ini"
    if headings:
        toc_items = "\n".join(
            f'<li class="toc-h{lvl}"><a href="#{hid}">{escape(htxt)}</a></li>'
            for lvl, hid, htxt in headings
        )
        toc_html = f'<aside class="toc" aria-label="{toc_title}"><div class="toc-title">{toc_title}</div><ul>\n{toc_items}\n</ul></aside>'
    else:
        toc_html = f'<aside class="toc" aria-label="{toc_title}"></aside>'

    prev_lbl = "Prev" if lang == "en" else "Sebelumnya"
    next_lbl = "Next" if lang == "en" else "Berikutnya"
    prev_html = f'<a href="{prev_item[0]}">&larr; {prev_lbl}: {escape(prev_item[1])}</a>' if prev_item else "<span></span>"
    next_html = f'<a href="{next_item[0]}">{next_lbl}: {escape(next_item[1])} &rarr;</a>' if next_item else "<span></span>"

    guide_lbl = "Start" if lang == "en" else "Mulai"
    oop_lbl = "OOP" if lang == "en" else "OOP"
    ref_lbl = "Reference" if lang == "en" else "Referensi"
    search_ph = "Search ( / )" if lang == "en" else "Cari ( / )"
    edit_lbl = "Edit on GitHub" if lang == "en" else "Sunting di GitHub"

    return f"""<!DOCTYPE html>
<html lang="{lang}" data-root="{root_pfx}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title_esc}</title>
  <meta name="description" content="{desc_esc}">
  <meta property="og:title" content="{title_esc}">
  <meta property="og:description" content="{desc_esc}">
  <meta property="og:type" content="article">
  <meta property="og:url" content="{canonical}">
  <link rel="canonical" href="{canonical}">
  <link rel="icon" type="image/svg+xml" href="{root_pfx}assets/chs-icon.svg">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/selawik/400.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/selawik/600.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/selawik/700.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/fantasque-sans-mono/index.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/fantasque-sans-mono/700.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/fantasque-sans-mono/400-italic.css">
  {THEME_INIT_JS}
  <link rel="stylesheet" href="{root_pfx}assets/chant.css">
</head>
<body>
  <div id="reading-bar" class="reading-bar" aria-hidden="true"></div>
  <header class="site-header">
    <div class="header-left">
      <button id="menu-toggle" class="btn-ctrl menu-toggle" type="button" aria-expanded="false">Menu</button>
      <a class="brand-link" href="index.html">
        <span class="brand-dot">.chs</span>
        <span>Chant</span>
      </a>
      <span class="ver-note">{VERSION}</span>
    </div>
    <div class="header-right">
      <nav class="top-nav" aria-label="Primary">
        <a href="01-getting-started.html">{guide_lbl}</a>
        <a href="10-value-oop-impl-and-priv.html">{oop_lbl}</a>
        <a href="16-reference-diagnostics-cli.html">{ref_lbl}</a>
      </nav>
      <div class="search-wrap">
        <input id="doc-search" class="search-input" type="search" placeholder="{search_ph}" aria-label="Search documentation">
        <div id="search-results" class="search-results" role="listbox"></div>
      </div>
      <div class="lang-switch"><strong>{cur_label}</strong> | <a href="{root_pfx}{other_lang}/{rel}">{other_label}</a></div>
      <button id="theme-toggle" class="btn-ctrl" type="button" aria-pressed="false">Dark</button>
    </div>
  </header>
  <div id="sidebar-backdrop" class="sidebar-backdrop"></div>
  <div class="shell">
    {sidebar_html}
    <main class="main-col">
      <article class="article">
        <!-- CHANT_ARTICLE_START -->
        {article_html.strip()}
        <!-- CHANT_ARTICLE_END -->
        <nav class="pager" aria-label="Section navigation">
          {prev_html}
          {next_html}
        </nav>
        <footer class="site-footer">
          <span>Chant {VERSION} &middot; <a href="https://github.com/yusrb2/chant-chs/blob/main/LICENSE">GPL-3.0</a></span>
          <span><a href="{edit_url}">{edit_lbl}</a></span>
        </footer>
      </article>
    </main>
    {toc_html}
  </div>
  <script src="{root_pfx}assets/chant.js" defer></script>
</body>
</html>
"""


def rebuild_all() -> None:
    search_entries = []
    sitemap_urls = [
        f"{BASE_URL}/index.html",
        f"{BASE_URL}/en/index.html",
        f"{BASE_URL}/id/index.html",
    ]

    for lang in ("en", "id"):
        idx_p = ROOT / lang / "index.html"
        if idx_p.exists():
            raw = idx_p.read_text(encoding="utf-8")
            m = re.search(r"<!-- CHANT_ARTICLE_START -->(.*?)<!-- CHANT_ARTICLE_END -->", raw, re.DOTALL)
            if m:
                art = m.group(1).strip()
                t = "Chant Language Manual" if lang == "en" else "Buku Panduan Bahasa Chant"
                d = (
                    "Step-by-step programming handbook for Chant (.chs), grounded in cognitive science."
                    if lang == "en"
                    else "Panduan belajar pemrograman Chant (.chs) bertahap dari dasar hingga pemrograman sistem."
                )
                first_ch = (DOCS[0][0], DOCS[0][1] if lang == "en" else DOCS[0][2])
                idx_p.write_text(render_page(lang, "index.html", t, d, art, None, first_ch), encoding="utf-8")

        for idx, (rel, title_en, title_id) in enumerate(DOCS):
            p = ROOT / lang / rel
            if not p.exists():
                continue
            raw = p.read_text(encoding="utf-8")
            m = re.search(r"<!-- CHANT_ARTICLE_START -->(.*?)<!-- CHANT_ARTICLE_END -->", raw, re.DOTALL)
            if not m:
                continue
            article_html = m.group(1).strip()
            title = title_en if lang == "en" else title_id
            lead_m = re.search(r'<p class="lead">(.*?)</p>', article_html, re.DOTALL)
            p_m = lead_m or re.search(r"<p>(.*?)</p>", article_html, re.DOTALL)
            desc = re.sub(r"<[^>]+>", "", unescape(p_m.group(1))) if p_m else title
            desc = re.sub(r"\s+", " ", desc).strip()[:160]

            prev_item = (DOCS[idx - 1][0], DOCS[idx - 1][1] if lang == "en" else DOCS[idx - 1][2]) if idx > 0 else None
            next_item = (DOCS[idx + 1][0], DOCS[idx + 1][1] if lang == "en" else DOCS[idx + 1][2]) if idx + 1 < len(DOCS) else None
            rendered = render_page(lang, rel, title, desc, article_html, prev_item, next_item)
            p.write_text(rendered, encoding="utf-8")

            insp = HtmlInspector()
            insp.feed(rendered)
            headings_str = " ".join(h[2] for h in insp.headings)
            plain_art = re.sub(r"<[^>]+>", " ", unescape(article_html))
            diag_codes = sorted(set(re.findall(r"\b(?:L\d{3}|P\d{3}|E\d{3}|W\d{3})\b", plain_art)))
            std_refs = sorted(set(re.findall(r"\bstd/[a-z_]+(?:\.chs)?\b", plain_art)))
            kw_extra = " ".join(diag_codes + std_refs)
            if kw_extra:
                headings_str = f"{headings_str} {kw_extra}".strip()
            search_entries.append({
                "lang": lang,
                "url": f"{lang}/{rel}",
                "title": title,
                "part": "Chant Manual" if lang == "en" else "Panduan Chant",
                "headings": headings_str,
                "summary": desc,
            })
            sitemap_urls.append(f"{BASE_URL}/{lang}/{rel}")

    (ROOT / "search-index.json").write_text(
        json.dumps(search_entries, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    sm_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in sitemap_urls:
        sm_lines.append(f"  <url><loc>{escape(u)}</loc></url>")
    sm_lines.append("</urlset>\n")
    (ROOT / "sitemap.xml").write_text("\n".join(sm_lines), encoding="utf-8")
    print(f"Built {len(search_entries)} search entries and {len(sitemap_urls)} sitemap URLs.")


def check_site() -> int:
    errors: list[str] = []
    required = [
        "index.html",
        "404.html",
        "robots.txt",
        "sitemap.xml",
        "search-index.json",
        "assets/chant.css",
        "assets/chant.js",
        "assets/chs-icon.svg",
    ]
    for r in required:
        if not (ROOT / r).is_file():
            errors.append(f"Missing required file: {r}")

    html_files = sorted(
        [ROOT / "index.html", ROOT / "404.html"]
        + list((ROOT / "en").rglob("*.html"))
        + list((ROOT / "id").rglob("*.html"))
    )

    page_ids: dict[Path, set[str]] = {}
    parsed: list[tuple[Path, HtmlInspector]] = []
    for f in html_files:
        if not f.exists():
            continue
        insp = HtmlInspector()
        insp.feed(f.read_text(encoding="utf-8"))
        page_ids[f.resolve()] = insp.ids
        parsed.append((f, insp))

    for f, insp in parsed:
        for href in insp.links:
            if href.startswith(("http://", "https://", "mailto:", "javascript:")):
                continue
            if href.startswith("#"):
                frag = href[1:]
                if frag and frag not in insp.ids:
                    errors.append(f"Broken anchor in {f.relative_to(ROOT)}: #{frag}")
                continue
            path_part, _, frag = href.partition("#")
            target = (f.parent / path_part).resolve()
            if not target.exists():
                errors.append(f"Broken link in {f.relative_to(ROOT)}: {href}")
            elif frag and frag not in page_ids.get(target, set()):
                errors.append(f"Broken target anchor in {f.relative_to(ROOT)}: {href}")

    en_rels = {p.relative_to(ROOT / "en") for p in (ROOT / "en").rglob("*.html")}
    id_rels = {p.relative_to(ROOT / "id") for p in (ROOT / "id").rglob("*.html")}
    for missing in sorted(en_rels - id_rels):
        errors.append(f"Missing Indonesian mirror: id/{missing}")
    for missing in sorted(id_rels - en_rels):
        errors.append(f"Missing English mirror: en/{missing}")

    try:
        idx_data = json.loads((ROOT / "search-index.json").read_text(encoding="utf-8"))
        for entry in idx_data:
            u = entry.get("url", "")
            if not (ROOT / u).is_file():
                errors.append(f"search-index.json points to missing file: {u}")
    except Exception as exc:
        errors.append(f"Invalid search-index.json: {exc}")

    try:
        ET.parse(ROOT / "sitemap.xml")
    except Exception as exc:
        errors.append(f"Invalid sitemap.xml: {exc}")

    if errors:
        print(f"Validation FAILED ({len(errors)} error(s)):")
        for e in errors[:40]:
            print(f"  - {e}")
        return 1

    print(f"Site check OK: {len(html_files)} HTML pages, {len(en_rels)} mirrored pages, 0 broken links/anchors.")
    return 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check_site())
    rebuild_all()
    sys.exit(check_site())
