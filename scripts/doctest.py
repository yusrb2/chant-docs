#!/usr/bin/env python3
"""Automated doc-test runner for Chant documentation code blocks."""

import html
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
CHANT_BIN = Path("/home/yusrTix/Projects/chant-lang/target/release/chant")

CODE_RE = re.compile(
    r'<code class="([^"]*language-chant[^"]*)">(.*?)</code>',
    re.DOTALL,
)


def run_doctests() -> int:
    if not CHANT_BIN.exists():
        print(f"ERROR: chant binary not found at {CHANT_BIN}")
        return 1

    checked = 0
    passed = 0
    failed = 0
    ignored = 0
    failures: list[str] = []

    pages = sorted(list(ROOT.glob("en/**/*.html")) + list(ROOT.glob("id/**/*.html")))
    with tempfile.TemporaryDirectory(prefix="chant_doctest_") as tmpdir:
        tmp_path = Path(tmpdir)
        idx = 0
        for page in pages:
            txt = page.read_text(encoding="utf-8")
            for m in CODE_RE.finditer(txt):
                cls = m.group(1)
                raw_code = html.unescape(m.group(2)).strip()
                if not raw_code:
                    continue
                if "doctest-ignore" in cls:
                    ignored += 1
                    continue
                idx += 1
                checked += 1
                chs_file = tmp_path / f"doc_{idx}.chs"
                chs_file.write_text(raw_code + "\n", encoding="utf-8")

                if "doctest-compile-fail" in cls:
                    res = subprocess.run(
                        [str(CHANT_BIN), "check", str(chs_file)],
                        capture_output=True,
                        text=True,
                    )
                    if res.returncode != 0:
                        passed += 1
                    else:
                        failed += 1
                        failures.append(f"{page.relative_to(ROOT)} (expected compile_fail, but check passed)")
                elif "doctest-test" in cls:
                    res = subprocess.run(
                        [str(CHANT_BIN), "test", str(chs_file)],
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
                        [str(CHANT_BIN), "check", "--strict", str(chs_file)],
                        capture_output=True,
                        text=True,
                    )
                    if res.returncode == 0:
                        passed += 1
                    else:
                        failed += 1
                        failures.append(f"{page.relative_to(ROOT)} (chant check --strict failed):\n{res.stdout}{res.stderr}")

    print(f"Doc-tests: checked={checked}, passed={passed}, failed={failed}, ignored={ignored}")
    for f in failures:
        print(f"  FAIL: {f}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run_doctests())
