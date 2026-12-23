#!/usr/bin/env python3
"""Static documentation normalizer, indexer, sitemap generator, and link/anchor checker."""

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

CURRICULUM = [
    (
        "Part I: Getting Started",
        "Bagian I: Memulai",
        [
            ("part-1-getting-started/01-overview-and-philosophy.html", "1. Overview & Philosophy", "1. Ikhtisar & Filosofi"),
            ("part-1-getting-started/02-installation-and-setup.html", "2. Installation & Setup", "2. Instalasi & Pengaturan"),
            ("part-1-getting-started/03-first-program-and-cli.html", "3. First Program & CLI Workflow", "3. Program Pertama & Alur CLI"),
        ],
    ),
    (
        "Part II: Core Fundamentals",
        "Bagian II: Dasar Bahasa",
        [
            ("part-2-fundamentals/04-lexical-structure-and-style.html", "4. Lexical Structure & Style", "4. Struktur Leksikal & Gaya"),
            ("part-2-fundamentals/05-variables-mutability-constants.html", "5. Variables, Mutability & Constants", "5. Variabel, Mutabilitas & Konstanta"),
            ("part-2-fundamentals/06-primitives-strings-conversions.html", "6. Primitives, Strings & Conversions", "6. Tipe Primitif, String & Konversi"),
            ("part-2-fundamentals/07-control-flow-and-loops.html", "7. Control Flow & Loops", "7. Alur Kontrol & Perulangan"),
            ("part-2-fundamentals/08-functions-and-explicit-calls.html", "8. Functions (task) & Explicit call", "8. Fungsi (task) & Pemanggilan call"),
        ],
    ),
    (
        "Part III: Data Modeling & Safety",
        "Bagian III: Pemodelan Data & Keamanan",
        [
            ("part-3-data-modeling/09-collections-and-slices.html", "9. Collections & Slices", "9. Koleksi & Slice"),
            ("part-3-data-modeling/10-tuples-and-records.html", "10. Tuples & Records", "10. Tuple & Record"),
            ("part-3-data-modeling/11-value-vs-mut-semantics.html", "11. Value vs. mut Semantics", "11. Semantik Nilai vs. mut"),
            ("part-3-data-modeling/12-error-handling-and-optionality.html", "12. Error Handling & Optionality", "12. Penanganan Error & Opsionalitas"),
            ("part-3-data-modeling/13-tagged-unions-and-match.html", "13. Tagged Unions & Exhaustive match", "13. Tagged Union & Exhaustive match"),
        ],
    ),
    (
        "Part IV: Architecture & Hybrid OOP",
        "Bagian IV: Arsitektur & OOP Hibrida",
        [
            ("part-4-architecture-and-oop/14-modules-and-visibility.html", "14. Modules & Visibility (pub)", "14. Modul & Visibilitas (pub)"),
            ("part-4-architecture-and-oop/15-closures-and-first-class-fn.html", "15. First-Class Functions & Closures", "15. Fungsi First-Class & Closure"),
            ("part-4-architecture-and-oop/16-hybrid-oop.html", "16. Hybrid OOP (class, interface, dyn)", "16. OOP Hibrida (class, interface, dyn)"),
        ],
    ),
    (
        "Part V: Ecosystem & Reference",
        "Bagian V: Ekosistem & Referensi",
        [
            ("part-5-ecosystem-and-reference/17-testing-and-verification.html", "17. Testing & Verification", "17. Pengujian & Verifikasi"),
            ("part-5-ecosystem-and-reference/18-standard-library-reference.html", "18. Standard Library Reference", "18. Referensi Pustaka Standar"),
            ("part-5-ecosystem-and-reference/19-web-development-chs-fwww.html", "19. Web Development (chs-fwww)", "19. Pengembangan Web (chs-fwww)"),
            ("part-5-ecosystem-and-reference/20-diagnostics-and-lints.html", "20. Diagnostics & Lints Reference", "20. Referensi Diagnostik & Lint"),
            ("part-5-ecosystem-and-reference/21-c99-lowering-and-performance.html", "21. C99 Lowering & Performance", "21. Lowering C99 & Performa"),
            ("part-5-ecosystem-and-reference/22-cheat-sheet.html", "22a. 1-Page Cheat Sheet", "22a. Lembar Contekan 1 Halaman"),
            ("part-5-ecosystem-and-reference/23-rosetta-stone.html", "22b. Rosetta Stone (Py / C / Go)", "22b. Batu Rosetta (Py / C / Go)"),
            ("part-5-ecosystem-and-reference/24-formal-grammar-ebnf.html", "22c. Formal Grammar (EBNF)", "22c. Tata Bahasa Formal (EBNF)"),
            ("part-5-ecosystem-and-reference/25-style-guide-migration-changelog.html", "22d. Style Guide, Migration & Changelog", "22d. Panduan Gaya, Migrasi & Riwayat"),
        ],
    ),
]


def flat_chapters() -> list[tuple[str, str, str, str, str]]:
    out = []
    for part_en, part_id, items in CURRICULUM:
        for rel, title_en, title_id in items:
            out.append((rel, part_en, part_id, title_en, title_id))
    return out


class HtmlInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.headings: list[tuple[int, str, str]] = []
        self._cur_h: int | None = None
        self._cur_id: str = ""
        self._h_buf: list[str] = []
        self._in_title = False
        self.title_buf: list[str] = []
        self._in_article = False
        self.text_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        amap = dict(attrs)
        if amap.get("id"):
            self.ids.add(amap["id"])
        if tag == "a" and amap.get("href"):
            self.links.append(amap["href"])
        if tag == "title":
            self._in_title = True
        if tag == "article":
            self._in_article = True
        if self._in_article and tag in ("h2", "h3"):
            self._cur_h = int(tag[1])
            self._cur_id = amap.get("id") or ""
            self._h_buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag == "article":
            self._in_article = False
        if self._cur_h is not None and tag == f"h{self._cur_h}":
            txt = re.sub(r"\s+", " ", "".join(self._h_buf)).strip()
            self.headings.append((self._cur_h, self._cur_id, txt))
            self._cur_h = None

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_buf.append(data)
        if self._cur_h is not None:
            self._h_buf.append(data)
        if self._in_article:
            self.text_buf.append(data)


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "section"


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
        if id_m:
            return m.group(0)
        return f'<h{lvl}{attrs} id="{hid}">{inner}</h{lvl}>'

    updated = re.sub(r"<h([23])([^>]*)>(.*?)</h\1>", repl, article_html, flags=re.DOTALL)
    return updated, headings


def render_chapter_page(
    lang: str,
    rel: str,
    title: str,
    part_label: str,
    description: str,
    article_html: str,
    prev_item: tuple[str, str] | None,
    next_item: tuple[str, str] | None,
) -> str:
    article_html, headings = ensure_heading_ids(article_html)
    root_pfx = "../" if rel == "index.html" else "../../"
    cur_pfx = "" if rel == "index.html" else "../"
    other_lang = "id" if lang == "en" else "en"
    other_label = "ID" if lang == "en" else "EN"
    cur_label = "EN" if lang == "en" else "ID"
    canonical = f"{BASE_URL}/{lang}/{rel}"
    edit_url = f"{GITHUB_EDIT_BASE}/{lang}/{rel}"
    page_title = f"{title} — Chant Documentation"
    desc_esc = escape(description, quote=True)
    title_esc = escape(page_title, quote=True)

    # Sidebar
    sb_lines = ['<aside class="sidebar" aria-label="Curriculum navigation">']
    sb_lines.append('<div class="nav-part"><ul class="nav-list">')
    overview_lbl = "Documentation Home" if lang == "en" else "Beranda Dokumentasi"
    ov_cls = ' class="active" aria-current="page"' if rel == "index.html" else ""
    sb_lines.append(f'<li><a href="{cur_pfx}index.html"{ov_cls}>{escape(overview_lbl)}</a></li>')
    sb_lines.append("</ul></div>")
    for part_en, part_id, items in CURRICULUM:
        p_lbl = part_en if lang == "en" else part_id
        sb_lines.append('<div class="nav-part">')
        sb_lines.append(f'<button class="nav-part-btn" type="button" aria-expanded="true">{escape(p_lbl)}</button>')
        sb_lines.append('<ul class="nav-list">')
        for item_rel, t_en, t_id in items:
            t_lbl = t_en if lang == "en" else t_id
            cls = ' class="active" aria-current="page"' if item_rel == rel else ""
            sb_lines.append(f'<li><a href="{cur_pfx}{item_rel}"{cls}>{escape(t_lbl)}</a></li>')
        sb_lines.append("</ul></div>")
    sb_lines.append("</aside>")
    sidebar_html = "\n".join(sb_lines)

    # TOC
    toc_title = "On This Page" if lang == "en" else "Di Halaman Ini"
    if headings:
        toc_items = "\n".join(
            f'<li class="toc-h{lvl}"><a href="#{hid}">{escape(htxt)}</a></li>'
            for lvl, hid, htxt in headings
        )
        toc_html = f'<aside class="toc" aria-label="{toc_title}"><div class="toc-title">{toc_title}</div><ul>\n{toc_items}\n</ul></aside>'
    else:
        toc_html = f'<aside class="toc" aria-label="{toc_title}"></aside>'

    # Pager
    prev_lbl = "Previous" if lang == "en" else "Sebelumnya"
    next_lbl = "Next" if lang == "en" else "Berikutnya"
    prev_html = (
        f'<a href="{cur_pfx}{prev_item[0]}">&larr; {prev_lbl}: {escape(prev_item[1])}</a>'
        if prev_item
        else "<span></span>"
    )
    next_html = (
        f'<a href="{cur_pfx}{next_item[0]}">{next_lbl}: {escape(next_item[1])} &rarr;</a>'
        if next_item
        else "<span></span>"
    )

    guide_lbl = "Guide" if lang == "en" else "Panduan"
    ref_lbl = "Reference" if lang == "en" else "Referensi"
    stdlib_lbl = "Stdlib" if lang == "en" else "Pustaka"
    search_ph = "Search ( / )" if lang == "en" else "Cari ( / )"
    edit_lbl = "Edit this page on GitHub" if lang == "en" else "Sunting halaman ini di GitHub"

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
  {THEME_INIT_JS}
  <link rel="stylesheet" href="{root_pfx}assets/chant.css">
</head>
<body>
  <header class="site-header">
    <div class="header-left">
      <button id="menu-toggle" class="btn-ctrl menu-toggle" type="button" aria-expanded="false">Menu</button>
      <a class="brand-link" href="{cur_pfx}index.html">
        <img src="{root_pfx}assets/chs-icon.svg" width="24" height="24" alt="chs">
        <span>Chant</span>
      </a>
      <span class="ver-badge">{VERSION}</span>
    </div>
    <div class="header-right">
      <nav class="top-nav" aria-label="Primary">
        <a href="{cur_pfx}part-1-getting-started/01-overview-and-philosophy.html">{guide_lbl}</a>
        <a href="{cur_pfx}part-5-ecosystem-and-reference/18-standard-library-reference.html">{stdlib_lbl}</a>
        <a href="{cur_pfx}part-5-ecosystem-and-reference/22-cheat-sheet.html">{ref_lbl}</a>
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
        <div class="breadcrumb">{escape(part_label)}</div>
        <!-- CHANT_ARTICLE_START -->
        {article_html.strip()}
        <!-- CHANT_ARTICLE_END -->
        <nav class="pager" aria-label="Chapter navigation">
          {prev_html}
          {next_html}
        </nav>
        <footer class="site-footer">
          <span>Chant {VERSION} &middot; <a href="https://github.com/yusrb2/chant-lang/blob/main/LICENSE">GPL-3.0</a></span>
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
    chapters = flat_chapters()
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
            m = re.search(
                r"<!-- CHANT_ARTICLE_START -->(.*?)<!-- CHANT_ARTICLE_END -->",
                raw,
                re.DOTALL,
            )
            if m:
                art = m.group(1).strip()
                t = "Chant Documentation Overview" if lang == "en" else "Ikhtisar Dokumentasi Chant"
                p_lbl = "Documentation" if lang == "en" else "Dokumentasi"
                d = (
                    "Complete sequential manual for the Chant programming language (Parts I-V)."
                    if lang == "en"
                    else "Manual berurutan lengkap untuk bahasa pemrograman Chant (Bagian I-V)."
                )
                first_ch = (chapters[0][0], chapters[0][3] if lang == "en" else chapters[0][4])
                idx_p.write_text(
                    render_chapter_page(lang, "index.html", t, p_lbl, d, art, None, first_ch),
                    encoding="utf-8",
                )
        for idx, (rel, part_en, part_id, title_en, title_id) in enumerate(chapters):
            p = ROOT / lang / rel
            if not p.exists():
                continue
            raw = p.read_text(encoding="utf-8")
            m = re.search(
                r"<!-- CHANT_ARTICLE_START -->(.*?)<!-- CHANT_ARTICLE_END -->",
                raw,
                re.DOTALL,
            )
            if not m:
                continue
            article_html = m.group(1).strip()
            part_lbl = part_en if lang == "en" else part_id
            title = title_en if lang == "en" else title_id
            # Extract lead or first paragraph for description
            lead_m = re.search(r'<p class="lead">(.*?)</p>', article_html, re.DOTALL)
            p_m = lead_m or re.search(r"<p>(.*?)</p>", article_html, re.DOTALL)
            desc = re.sub(r"<[^>]+>", "", unescape(p_m.group(1))) if p_m else title
            desc = re.sub(r"\s+", " ", desc).strip()[:160]

            prev_item = (
                (chapters[idx - 1][0], chapters[idx - 1][3] if lang == "en" else chapters[idx - 1][4])
                if idx > 0
                else None
            )
            next_item = (
                (chapters[idx + 1][0], chapters[idx + 1][3] if lang == "en" else chapters[idx + 1][4])
                if idx + 1 < len(chapters)
                else None
            )
            rendered = render_chapter_page(lang, rel, title, part_lbl, desc, article_html, prev_item, next_item)
            p.write_text(rendered, encoding="utf-8")

            insp = HtmlInspector()
            insp.feed(rendered)
            headings_str = " ".join(h[2] for h in insp.headings)
            search_entries.append({
                "lang": lang,
                "url": f"{lang}/{rel}",
                "title": title,
                "part": part_lbl,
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
    print(f"Built {len(search_entries)} chapter search entries and {len(sitemap_urls)} sitemap URLs.")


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

    # Mirror check EN <-> ID
    en_rels = {p.relative_to(ROOT / "en") for p in (ROOT / "en").rglob("*.html")}
    id_rels = {p.relative_to(ROOT / "id") for p in (ROOT / "id").rglob("*.html")}
    for missing in sorted(en_rels - id_rels):
        errors.append(f"Missing Indonesian mirror: id/{missing}")
    for missing in sorted(id_rels - en_rels):
        errors.append(f"Missing English mirror: en/{missing}")

    # Validate search-index.json
    try:
        idx_data = json.loads((ROOT / "search-index.json").read_text(encoding="utf-8"))
        for entry in idx_data:
            u = entry.get("url", "")
            if not (ROOT / u).is_file():
                errors.append(f"search-index.json points to missing file: {u}")
    except Exception as exc:
        errors.append(f"Invalid search-index.json: {exc}")

    # Validate sitemap.xml
    try:
        ET.parse(ROOT / "sitemap.xml")
    except Exception as exc:
        errors.append(f"Invalid sitemap.xml: {exc}")

    if errors:
        print(f"Validation FAILED ({len(errors)} error(s)):")
        for e in errors[:40]:
            print(f"  - {e}")
        return 1

    print(f"Site check OK: {len(html_files)} HTML pages, {len(en_rels)} mirrored chapters, 0 broken links/anchors.")
    return 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check_site())
    rebuild_all()
    sys.exit(check_site())
