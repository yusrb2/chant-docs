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
        replacements = [
            (
                r'<div class="nav-group">\s*<div class="nav-group-title">01\. Getting Started</div>.*?</ul>\s*</div>',
                '<div class="nav-group">\n'
                '    <div class="nav-group-title">01. Getting Started</div>\n'
                '    <ul class="nav-list">\n'
                '      <li><a href="../01-getting-started/installation.html">Installation</a></li>\n'
                '      <li><a href="../01-getting-started/first-program.html">First Program</a></li>\n'
                '      <li><a href="../01-getting-started/chant-by-example.html">Chant by Example</a></li>\n'
                '      <li><a href="../01-getting-started/project-layout.html">Project Layout</a></li>\n'
                '      <li><a href="../01-getting-started/editor-and-formatting.html">Editor &amp; Formatting</a></li>\n'
                '    </ul>\n'
                '  </div>',
            ),
            (
                r'<div class="nav-group">\s*<div class="nav-group-title">02\. Language Guide</div>.*?</ul>\s*</div>',
                '<div class="nav-group">\n'
                '    <div class="nav-group-title">02. Language Guide</div>\n'
                '    <ul class="nav-list">\n'
                '      <li><a href="../02-language-guide/lexical-structure.html">Lexical Structure</a></li>\n'
                '      <li><a href="../02-language-guide/variables-and-types.html">Variables &amp; Types</a></li>\n'
                '      <li><a href="../02-language-guide/operators-and-expressions.html">Operators &amp; Expressions</a></li>\n'
                '      <li><a href="../02-language-guide/control-flow-and-guards.html">Control Flow &amp; Guards</a></li>\n'
                '      <li><a href="../02-language-guide/functions-and-purity.html">Functions &amp; Purity</a></li>\n'
                '      <li><a href="../02-language-guide/collections-and-strings.html">Collections &amp; Strings</a></li>\n'
                '      <li><a href="../02-language-guide/enums-and-pattern-matching.html">Enums &amp; Pattern Matching</a></li>\n'
                '      <li><a href="../02-language-guide/modules-and-imports.html">Modules &amp; Imports</a></li>\n'
                '      <li><a href="../02-language-guide/from-oop-to-chant.html">From OOP to Chant</a></li>\n'
                '      <li><a href="../02-language-guide/migration-guides.html">Migration Guides</a></li>\n'
                '    </ul>\n'
                '  </div>',
            ),
            (
                r'<div class="nav-group">\s*<div class="nav-group-title">05\. C Interop &amp; Performance</div>.*?</ul>\s*</div>',
                '<div class="nav-group">\n'
                '    <div class="nav-group-title">05. C Interop &amp; Performance</div>\n'
                '    <ul class="nav-list">\n'
                '      <li><a href="../05-c-interop-and-performance/zero-copy-slices.html">Zero-Copy Slices</a></li>\n'
                '      <li><a href="../05-c-interop-and-performance/memory-model.html">Memory Model</a></li>\n'
                '      <li><a href="../05-c-interop-and-performance/os-support.html">OS &amp; Toolchain Matrix</a></li>\n'
                '      <li><a href="../05-c-interop-and-performance/open-benchmarks.html">Open Benchmarks</a></li>\n'
                '      <li><a href="../05-c-interop-and-performance/memory-and-codegen.html">Memory &amp; Codegen</a></li>\n'
                '      <li><a href="../05-c-interop-and-performance/c-ffi-overview.html">C FFI Overview</a></li>\n'
                '      <li><a href="../05-c-interop-and-performance/benchmarking.html">Benchmarking</a></li>\n'
                '    </ul>\n'
                '  </div>',
            ),
            (
                r'<div class="nav-group">\s*<div class="nav-group-title">06\. Compiler Internals</div>.*?</ul>\s*</div>',
                '<div class="nav-group">\n'
                '    <div class="nav-group-title">06. Compiler Internals</div>\n'
                '    <ul class="nav-list">\n'
                '      <li><a href="../06-compiler-internals/pipeline-overview.html">Pipeline Overview</a></li>\n'
                '      <li><a href="../06-compiler-internals/frontend-lexer-parser-ast.html">Frontend (Lexer, Parser, AST)</a></li>\n'
                '      <li><a href="../06-compiler-internals/semantic-checker-and-ir.html">Semantic Checker &amp; IR</a></li>\n'
                '      <li><a href="../06-compiler-internals/c-backend-codegen.html">C Backend Codegen</a></li>\n'
                '      <li><a href="../06-compiler-internals/design-rationale.html">Design Rationale</a></li>\n'
                '    </ul>\n'
                '  </div>',
            ),
            (
                r'<div class="nav-group">\s*<div class="nav-group-title">07\. Ecosystem</div>.*?</ul>\s*</div>',
                '<div class="nav-group">\n'
                '    <div class="nav-group-title">07. Ecosystem</div>\n'
                '    <ul class="nav-list">\n'
                '      <li><a href="../07-ecosystem/chs-fwww.html">Case Study: chs-fwww</a></li>\n'
                '      <li><a href="../07-ecosystem/chs-cli.html">Library: chs-cli</a></li>\n'
                '      <li><a href="../07-ecosystem/chs-json.html">Library: chs-json</a></li>\n'
                '      <li><a href="../07-ecosystem/chs-str.html">Library: chs-str</a></li>\n'
                '      <li><a href="../07-ecosystem/chs-math.html">Case Study: chs-math</a></li>\n'
                '      <li><a href="../07-ecosystem/writing-libraries.html">Library Authoring Guide</a></li>\n'
                '      <li><a href="../07-ecosystem/cookbook.html">Cookbook &amp; Recipes</a></li>\n'
                '      <li><a href="../07-ecosystem/releases.html">Releases &amp; Status</a></li>\n'
                '    </ul>\n'
                '  </div>',
            ),
            (
                r'<div class="nav-group">\s*<div class="nav-group-title">08\. Reference</div>.*?</ul>\s*</div>',
                '<div class="nav-group">\n'
                '    <div class="nav-group-title">08. Reference</div>\n'
                '    <ul class="nav-list">\n'
                '      <li><a href="../08-reference/cheatsheet.html">One-Page Cheat Sheet</a></li>\n'
                '      <li><a href="../08-reference/grammar-spec.html">Grammar &amp; Precedence</a></li>\n'
                '      <li><a href="../08-reference/language-grammar.html">Language Grammar</a></li>\n'
                '      <li><a href="../08-reference/keywords-and-builtins.html">Keywords &amp; Builtins</a></li>\n'
                '      <li><a href="../08-reference/diagnostics-catalog.html">Diagnostics Catalog</a></li>\n'
                '      <li><a href="../08-reference/error-encyclopedia.html">Error Encyclopedia</a></li>\n'
                '      <li><a href="../08-reference/symbol-index.html">Global Symbol Index</a></li>\n'
                '      <li><a href="../08-reference/glossary.html">Glossary</a></li>\n'
                '      <li><a href="../08-reference/troubleshooting.html">Troubleshooting</a></li>\n'
                '      <li><a href="../08-reference/offline.html">Offline Bundle</a></li>\n'
                '    </ul>\n'
                '  </div>',
            ),
        ]
        for pat, rep in replacements:
            sidebar_html = re.sub(pat, rep, sidebar_html, flags=re.DOTALL)
        return sidebar_html

    replacements_id = [
        (
            r'<div class="nav-group">\s*<div class="nav-group-title">01\. Mulai Cepat</div>.*?</ul>\s*</div>',
            '<div class="nav-group">\n'
            '    <div class="nav-group-title">01. Mulai Cepat</div>\n'
            '    <ul class="nav-list">\n'
            '      <li><a href="../01-getting-started/installation.html">Instalasi</a></li>\n'
            '      <li><a href="../01-getting-started/first-program.html">Program Pertama</a></li>\n'
            '      <li><a href="../01-getting-started/chant-by-example.html">Chant by Example</a></li>\n'
            '      <li><a href="../01-getting-started/project-layout.html">Tata Letak Proyek</a></li>\n'
            '      <li><a href="../01-getting-started/editor-and-formatting.html">Editor &amp; Pemformatan</a></li>\n'
            '    </ul>\n'
            '  </div>',
        ),
        (
            r'<div class="nav-group">\s*<div class="nav-group-title">02\. Panduan Bahasa</div>.*?</ul>\s*</div>',
            '<div class="nav-group">\n'
            '    <div class="nav-group-title">02. Panduan Bahasa</div>\n'
            '    <ul class="nav-list">\n'
            '      <li><a href="../02-language-guide/lexical-structure.html">Struktur Leksikal</a></li>\n'
            '      <li><a href="../02-language-guide/variables-and-types.html">Variabel &amp; Tipe</a></li>\n'
            '      <li><a href="../02-language-guide/operators-and-expressions.html">Operator &amp; Ekspresi</a></li>\n'
            '      <li><a href="../02-language-guide/control-flow-and-guards.html">Alur Kontrol &amp; Guard</a></li>\n'
            '      <li><a href="../02-language-guide/functions-and-purity.html">Fungsi &amp; Kemurnian</a></li>\n'
            '      <li><a href="../02-language-guide/collections-and-strings.html">Koleksi &amp; String</a></li>\n'
            '      <li><a href="../02-language-guide/enums-and-pattern-matching.html">Enum &amp; Pattern Matching</a></li>\n'
            '      <li><a href="../02-language-guide/modules-and-imports.html">Modul &amp; Impor</a></li>\n'
            '      <li><a href="../02-language-guide/from-oop-to-chant.html">Dari OOP ke Chant</a></li>\n'
            '      <li><a href="../02-language-guide/migration-guides.html">Panduan Migrasi</a></li>\n'
            '    </ul>\n'
            '  </div>',
        ),
        (
            r'<div class="nav-group">\s*<div class="nav-group-title">05\. Interop C &amp; Performa</div>.*?</ul>\s*</div>',
            '<div class="nav-group">\n'
            '    <div class="nav-group-title">05. Interop C &amp; Performa</div>\n'
            '    <ul class="nav-list">\n'
            '      <li><a href="../05-c-interop-and-performance/zero-copy-slices.html">Slice Zero-Copy</a></li>\n'
            '      <li><a href="../05-c-interop-and-performance/memory-model.html">Model Memori</a></li>\n'
            '      <li><a href="../05-c-interop-and-performance/os-support.html">Dukungan OS</a></li>\n'
            '      <li><a href="../05-c-interop-and-performance/open-benchmarks.html">Benchmark Terbuka</a></li>\n'
            '      <li><a href="../05-c-interop-and-performance/memory-and-codegen.html">Memori &amp; Codegen</a></li>\n'
            '      <li><a href="../05-c-interop-and-performance/c-ffi-overview.html">Ringkasan FFI C</a></li>\n'
            '      <li><a href="../05-c-interop-and-performance/benchmarking.html">Benchmarking</a></li>\n'
            '    </ul>\n'
            '  </div>',
        ),
        (
            r'<div class="nav-group">\s*<div class="nav-group-title">06\. Internal Compiler</div>.*?</ul>\s*</div>',
            '<div class="nav-group">\n'
            '    <div class="nav-group-title">06. Internal Compiler</div>\n'
            '    <ul class="nav-list">\n'
            '      <li><a href="../06-compiler-internals/pipeline-overview.html">Ringkasan Pipeline</a></li>\n'
            '      <li><a href="../06-compiler-internals/frontend-lexer-parser-ast.html">Frontend (Lexer, Parser, AST)</a></li>\n'
            '      <li><a href="../06-compiler-internals/semantic-checker-and-ir.html">Semantic Checker &amp; IR</a></li>\n'
            '      <li><a href="../06-compiler-internals/c-backend-codegen.html">Codegen Backend C</a></li>\n'
            '      <li><a href="../06-compiler-internals/design-rationale.html">Design Rationale</a></li>\n'
            '    </ul>\n'
            '  </div>',
        ),
        (
            r'<div class="nav-group">\s*<div class="nav-group-title">07\. Ekosistem</div>.*?</ul>\s*</div>',
            '<div class="nav-group">\n'
            '    <div class="nav-group-title">07. Ekosistem</div>\n'
            '    <ul class="nav-list">\n'
            '      <li><a href="../07-ecosystem/chs-fwww.html">Studi Kasus: chs-fwww</a></li>\n'
            '      <li><a href="../07-ecosystem/chs-cli.html">Library: chs-cli</a></li>\n'
            '      <li><a href="../07-ecosystem/chs-json.html">Library: chs-json</a></li>\n'
            '      <li><a href="../07-ecosystem/chs-str.html">Library: chs-str</a></li>\n'
            '      <li><a href="../07-ecosystem/chs-math.html">Studi Kasus: chs-math</a></li>\n'
            '      <li><a href="../07-ecosystem/writing-libraries.html">Panduan Library</a></li>\n'
            '      <li><a href="../07-ecosystem/cookbook.html">Cookbook &amp; Resep</a></li>\n'
            '      <li><a href="../07-ecosystem/releases.html">Rilis &amp; Status</a></li>\n'
            '    </ul>\n'
            '  </div>',
        ),
        (
            r'<div class="nav-group">\s*<div class="nav-group-title">08\. Referensi</div>.*?</ul>\s*</div>',
            '<div class="nav-group">\n'
            '    <div class="nav-group-title">08. Referensi</div>\n'
            '    <ul class="nav-list">\n'
            '      <li><a href="../08-reference/cheatsheet.html">Cheat Sheet</a></li>\n'
            '      <li><a href="../08-reference/grammar-spec.html">Grammar &amp; Precedence</a></li>\n'
            '      <li><a href="../08-reference/language-grammar.html">Tata Bahasa</a></li>\n'
            '      <li><a href="../08-reference/keywords-and-builtins.html">Kata Kunci &amp; Builtin</a></li>\n'
            '      <li><a href="../08-reference/diagnostics-catalog.html">Katalog Diagnostik</a></li>\n'
            '      <li><a href="../08-reference/error-encyclopedia.html">Ensiklopedia Error</a></li>\n'
            '      <li><a href="../08-reference/symbol-index.html">Indeks Simbol Global</a></li>\n'
            '      <li><a href="../08-reference/glossary.html">Glosarium</a></li>\n'
            '      <li><a href="../08-reference/troubleshooting.html">Pemecahan Masalah</a></li>\n'
            '      <li><a href="../08-reference/offline.html">Bundel Offline</a></li>\n'
            '    </ul>\n'
            '  </div>',
        ),
    ]
    for pat, rep in replacements_id:
        sidebar_html = re.sub(pat, rep, sidebar_html, flags=re.DOTALL)
    return sidebar_html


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

        if 'rel="canonical"' not in updated:
            updated = updated.replace(
                "</head>", f'  <link rel="canonical" href="{BASE_URL}/{rel}">\n</head>', 1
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

    # Generate robots.txt, llms.txt, and llms-full.txt
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )
    llms_lines = ["# Chant Documentation (llms.txt)", "", "Official bilingual reference for chant-lang v1.1.0 and chs-* ecosystem packages.", ""]
    llms_full_lines = ["# Chant Documentation — Full Plaintext Reference", ""]
    for item in search_items:
        llms_lines.append(f"- [{item['title']}]({BASE_URL}/{item['url']}): {item['snippet']}")
        if item["url"].startswith("en/"):
            llms_full_lines.append(f"## {item['title']} ({item['url']})")
            llms_full_lines.append(f"Headings: {item['headings']}")
            llms_full_lines.append(item["snippet"])
            llms_full_lines.append("")
    (ROOT / "llms.txt").write_text("\n".join(llms_lines) + "\n", encoding="utf-8")
    (ROOT / "llms-full.txt").write_text("\n".join(llms_full_lines) + "\n", encoding="utf-8")

    # Generate single-page offline HTML bundle (chant-docs-offline.html)
    css_inline = (ROOT / "assets/style.css").read_text(encoding="utf-8")
    en_subpages = sorted(ROOT.glob("en/*/*.html"))
    toc_links: list[str] = []
    sections: list[str] = []
    for p in en_subpages:
        txt = p.read_text(encoding="utf-8")
        m_art = re.search(r"<article>(.*?)</article>", txt, flags=re.DOTALL)
        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", txt, flags=re.DOTALL)
        if not m_art:
            continue
        sec_id = p.relative_to(ROOT).as_posix().replace("/", "-").replace(".html", "")
        title_txt = clean_ws(re.sub(r"<[^>]+>", "", m_h1.group(1))) if m_h1 else sec_id
        toc_links.append(f'<li><a href="#{sec_id}">{title_txt}</a></li>')
        body_clean = re.sub(r'<nav class="page-nav".*?</nav>', "", m_art.group(1), flags=re.DOTALL)
        body_clean = re.sub(r'<footer class="site-footer".*?</footer>', "", body_clean, flags=re.DOTALL)
        sections.append(f'<section id="{sec_id}">\n{body_clean}\n</section><hr>')

    offline_html = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "<title>Chant v1.1.0 Offline Documentation Bundle</title>\n"
        f"<style>\n{css_inline}\n.offline-wrap{{max-width:82ch;margin:2rem auto;padding:0 1.5rem;}}\n</style>\n"
        "</head>\n<body>\n<div class=\"offline-wrap\">\n"
        "<h1>Chant v1.1.0 — Offline Documentation Bundle</h1>\n"
        f"<ul>{''.join(toc_links)}</ul><hr>\n{''.join(sections)}\n"
        "</div>\n</body>\n</html>\n"
    )
    (ROOT / "chant-docs-offline.html").write_text(offline_html, encoding="utf-8")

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
