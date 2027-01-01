#!/usr/bin/env python3
"""Automated doc-test runner for Chant documentation code blocks."""

import html
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent

CODE_RE = re.compile(
    r'(?:<!--\s*(doctest:[^\s>]+)\s*-->\s*)?'
    r'(?:<div class="code-wrap"[^>]*>.*?</div>\s*)?'
    r'<code class="([^"]*language-(?:chant|chs)[^"]*)">(.*?)</code>',
    re.DOTALL,
)


def resolve_chant_bin() -> Path | None:
    env_bin = os.environ.get("CHANT_BIN")
    if env_bin and Path(env_bin).is_file():
        return Path(env_bin)
    which_bin = shutil.which("chant")
    if which_bin:
        return Path(which_bin)
    for candidate in (
        Path.home() / ".local/bin/chant",
        Path("/home/yusrTix/Projects/chant-lang/target/release/chant"),
    ):
        if candidate.is_file():
            return candidate
    return None


def run_doctests() -> int:
    chant_bin = resolve_chant_bin()
    require_chant = os.environ.get("REQUIRE_CHANT") == "1"
    if chant_bin is None:
        msg = "WARN: `chant` compiler binary not found in PATH or CHANT_BIN."
        print(msg)
        return 1 if require_chant else 0

    checked = 0
    passed = 0
    failed = 0
    skipped = 0
    skip_reasons: dict[str, int] = {}
    failures: list[str] = []

    pages = sorted(list(ROOT.glob("en/**/*.html")) + list(ROOT.glob("id/**/*.html")))
    with tempfile.TemporaryDirectory(prefix="chant_doctest_") as tmpdir:
        tmp_path = Path(tmpdir)
        idx = 0
        for page in pages:
            txt = page.read_text(encoding="utf-8")
            # Scan both HTML-comment directives immediately preceding a code-wrap and classes
            pos = 0
            for m in re.finditer(r'<code class="([^"]*language-(?:chant|chs)[^"]*)">(.*?)</code>', txt, re.DOTALL):
                cls = m.group(1)
                raw_code = html.unescape(m.group(2)).strip()
                prefix = txt[max(pos, m.start() - 320):m.start()]
                pos = m.end()
                skip_m = re.findall(r'<!--\s*(doctest:skip[^\s>]*)\s*-->', prefix)
                fail_m = re.findall(r'<!--\s*doctest:expect-fail=([A-Z]\d{3})\s*-->', prefix)
                if not raw_code:
                    continue
                if "doctest-skip" in cls or "doctest-ignore" in cls or skip_m:
                    reason = skip_m[-1] if skip_m else "doctest-skip"
                    skipped += 1
                    skip_reasons[reason] = skip_reasons.get(reason, 0) + 1
                    continue

                idx += 1
                checked += 1
                chs_file = tmp_path / f"doc_{idx}.chs"
                chs_file.write_text(raw_code + "\n", encoding="utf-8")

                if fail_m:
                    expect_code = fail_m[-1]
                    res = subprocess.run(
                        [str(chant_bin), "check", "--strict", str(chs_file)],
                        capture_output=True,
                        text=True,
                    )
                    combined = res.stdout + res.stderr
                    if res.returncode != 0 and f"[{expect_code}]" in combined:
                        passed += 1
                    else:
                        failed += 1
                        failures.append(
                            f"{page.relative_to(ROOT)} (expected fail [{expect_code}], rc={res.returncode}):\n{combined}"
                        )
                elif "doctest-compile-fail" in cls:
                    res = subprocess.run(
                        [str(chant_bin), "check", str(chs_file)],
                        capture_output=True,
                        text=True,
                    )
                    if res.returncode != 0:
                        passed += 1
                    else:
                        failed += 1
                        failures.append(f"{page.relative_to(ROOT)} (expected compile-fail, passed)")
                elif "doctest-test" in cls:
                    res = subprocess.run(
                        [str(chant_bin), "test", str(chs_file)],
                        capture_output=True,
                        text=True,
                    )
                    if res.returncode == 0:
                        passed += 1
                    else:
                        failed += 1
                        failures.append(f"{page.relative_to(ROOT)} (doctest-test failed):\n{res.stdout}{res.stderr}")
                else:
                    res = subprocess.run(
                        [str(chant_bin), "check", "--strict", str(chs_file)],
                        capture_output=True,
                        text=True,
                    )
                    if res.returncode == 0:
                        passed += 1
                    else:
                        failed += 1
                        failures.append(f"{page.relative_to(ROOT)} (`chant check --strict` failed):\n{res.stdout}{res.stderr}")

    print(f"Doc-tests ({chant_bin}): checked={checked}, passed={passed}, failed={failed}, skipped={skipped}")
    if skip_reasons:
        details = ", ".join(f"{k}={v}" for k, v in sorted(skip_reasons.items()))
        print(f"  Skipped breakdown: {details}")
    for f in failures:
        print(f"  FAIL: {f}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run_doctests())
