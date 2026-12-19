#!/usr/bin/env python3
"""Build, normalize, index, and validate the Chant static documentation site."""

from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://yusrb2.github.io/chant-docs"

GOOGLE_FONTS_RE = re.compile(
    r'\s*<link[^>]+href="https://fonts\.(?:googleapis|gstatic)\.com[^"]*"[^>]*>\s*',
    re.IGNORECASE,
)


class PageExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_title = False
        self.in_main = False
        self.in_heading = False
        self.title_parts: list[str] = []
        self.heading_parts: list[str] = []
        self.text_parts: list[str] = []
        self.ids: set[str] = set()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if "id" in attr_map and attr_map["id"]:
            self.ids.add(attr_map["id"])
        if tag == "a" and "href" in attr_map and attr_map["href"]:
            self.links.append(attr_map["href"])
        if tag == "title":
            self.in_title = True
        if tag == "main":
            self.in_main = True
        if self.in_main and tag in ("h1", "h2", "h3"):
            self.in_heading = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag == "main":
            self.in_main = False
        if tag in ("h1", "h2", "h3"):
            self.in_heading = False
            self.heading_parts.append(" ")

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_heading:
            self.heading_parts.append(data)
        if self.in_main:
            self.text_parts.append(data)


def clean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def update_ecosystem_nav(sidebar_html: str, lang: str) -> str:
    if lang == "en":
        new_eco = (
            '<div class="nav-group">\n'
            '    <div class="nav-group-title">07. Ecosystem</div>\n'
            '    <ul class="nav-list">\n'
            '      <li><a href="../07-ecosystem/chs-fwww.html">Case Study: chs-fwww</a></li>\n'
            '      <li><a href="../07-ecosystem/chs-cli.html">Library: chs-cli</a></li>\n'
            '      <li><a href="../07-ecosystem/chs-json.html">Library: chs-json</a></li>\n'
            '      <li><a href="../07-ecosystem/chs-str.html">Library: chs-str</a></li>\n'
            '      <li><a href="../07-ecosystem/chs-math.html">Case Study: chs-math</a></li>\n'
            '      <li><a href="../07-ecosystem/cookbook.html">Cookbook &amp; Recipes</a></li>\n'
            '    </ul>\n'
            '  </div>'
        )
        return re.sub(
            r'<div class="nav-group">\s*<div class="nav-group-title">07\. Ecosystem</div>.*?</ul>\s*</div>',
            new_eco,
            sidebar_html,
            flags=re.DOTALL,
        )
    new_eco = (
        '<div class="nav-group">\n'
        '    <div class="nav-group-title">07. Ekosistem</div>\n'
        '    <ul class="nav-list">\n'
        '      <li><a href="../07-ecosystem/chs-fwww.html">Studi Kasus: chs-fwww</a></li>\n'
        '      <li><a href="../07-ecosystem/chs-cli.html">Library: chs-cli</a></li>\n'
        '      <li><a href="../07-ecosystem/chs-json.html">Library: chs-json</a></li>\n'
        '      <li><a href="../07-ecosystem/chs-str.html">Library: chs-str</a></li>\n'
        '      <li><a href="../07-ecosystem/chs-math.html">Studi Kasus: chs-math</a></li>\n'
        '      <li><a href="../07-ecosystem/cookbook.html">Cookbook &amp; Resep</a></li>\n'
        '    </ul>\n'
        '  </div>'
    )
    return re.sub(
        r'<div class="nav-group">\s*<div class="nav-group-title">07\. Ekosistem</div>.*?</ul>\s*</div>',
        new_eco,
        sidebar_html,
        flags=re.DOTALL,
    )


def extract_sidebar(html_path: Path) -> str:
    txt = html_path.read_text(encoding="utf-8")
    m = re.search(r'<aside class="sidebar"[^>]*>.*?</aside>', txt, flags=re.DOTALL)
    if not m:
        raise RuntimeError(f"Missing sidebar in {html_path}")
    sidebar = re.sub(r'\s+class="active"', "", m.group(0))
    return sidebar


def normalize_pages() -> list[Path]:
    en_sidebar = update_ecosystem_nav(extract_sidebar(ROOT / "en/07-ecosystem/chs-fwww.html"), "en")
    id_sidebar = update_ecosystem_nav(extract_sidebar(ROOT / "id/07-ecosystem/chs-fwww.html"), "id")

    all_pages = sorted(
        list(ROOT.glob("en/**/*.html")) + list(ROOT.glob("id/**/*.html")) + [ROOT / "index.html"]
    )
    for page in all_pages:
        raw = page.read_text(encoding="utf-8")
        updated = GOOGLE_FONTS_RE.sub("\n  ", raw)
        rel = page.relative_to(ROOT).as_posix()

        # Sync sidebar on subpages (depth 2: en/<cat>/<page>.html)
        parts = page.relative_to(ROOT).parts
        if len(parts) == 3 and parts[0] in ("en", "id"):
            lang = parts[0]
            base_sb = en_sidebar if lang == "en" else id_sidebar
            target_href = f"../{parts[1]}/{parts[2]}"
            sb_active = base_sb.replace(
                f'<a href="{target_href}">', f'<a class="active" href="{target_href}">'
            )
            updated = re.sub(
                r'<aside class="sidebar"[^>]*>.*?</aside>',
                lambda _: sb_active,
                updated,
                count=1,
                flags=re.DOTALL,
            )
            if 'class="toc-panel"' not in updated:
                toc_title = "Pada Halaman Ini" if lang == "id" else "On This Page"
                toc_html = f'    <aside class="toc-panel"><div class="toc-title">{toc_title}</div><ul id="toc-list" class="toc-list"></ul></aside>\n  </div>'
                updated = re.sub(r'</main>\s*</div>', f'</main>\n{toc_html}', updated, count=1)

        if 'name="description"' not in updated:
            m_title = re.search(r"<title>(.*?)</title>", updated, flags=re.DOTALL)
            desc = clean_ws(m_title.group(1)) if m_title else f"Chant documentation: {rel}"
            updated = updated.replace(
                "</title>", f'</title>\n  <meta name="description" content="{desc}">', 1
            )

        if updated != raw:
            page.write_text(updated, encoding="utf-8")
    return all_pages


def build_index_and_validate(pages: list[Path]) -> tuple[int, list[str]]:
    search_items: list[dict[str, str]] = []
    page_ids: dict[Path, set[str]] = {}
    page_links: dict[Path, list[str]] = {}

    for page in pages:
        txt = page.read_text(encoding="utf-8")
        parser = PageExtractor()
        parser.feed(txt)
        page_ids[page] = parser.ids
        page_links[page] = parser.links

        rel = page.relative_to(ROOT).as_posix()
        if rel != "index.html":
            title = clean_ws("".join(parser.title_parts)).replace(" — Chant Documentation", "").replace(" — Dokumentasi Chant", "")
            headings = clean_ws("".join(parser.heading_parts))
            body = clean_ws("".join(parser.text_parts))
            snippet = body[:140] + ("..." if len(body) > 140 else "")
            search_items.append({
                "title": title,
                "headings": headings,
                "snippet": snippet,
                "url": rel,
            })

    (ROOT / "search-index.json").write_text(
        json.dumps(search_items, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    sitemap_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for page in pages:
        rel = page.relative_to(ROOT).as_posix()
        sitemap_lines.append(f"  <url><loc>{BASE_URL}/{rel}</loc></url>")
    sitemap_lines.append("</urlset>\n")
    (ROOT / "sitemap.xml").write_text("\n".join(sitemap_lines), encoding="utf-8")

    broken: list[str] = []
    for page, links in page_links.items():
        for href in links:
            if href.startswith(("http://", "https://", "mailto:", "javascript:")):
                continue
            if href.startswith("#"):
                # JS dynamically assigns IDs to h2/h3 without static ids; only check static if present
                continue
            path_part = href.split("#", 1)[0]
            target = (page.parent / path_part).resolve()
            if not target.exists():
                broken.append(f"{page.relative_to(ROOT)} -> {href}")

    return len(pages), broken


def main() -> int:
    pages = normalize_pages()
    total, broken = build_index_and_validate(pages)
    css_sz = (ROOT / "assets/style.css").stat().st_size
    js_sz = (ROOT / "assets/app.js").stat().st_size
    idx_sz = (ROOT / "search-index.json").stat().st_size
    print(f"Pages processed: {total}")
    print(f"Assets: style.css={css_sz} B, app.js={js_sz} B, search-index.json={idx_sz} B")
    print(f"Broken internal links: {len(broken)}")
    for b in broken:
        print(f"  BROKEN: {b}")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
