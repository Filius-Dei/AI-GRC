"""Check that every external link in the documentation and catalogs responds.

    python scripts/check_links.py

Prints one line per URL. Exit code is 1 if any GitHub link fails (those must work);
failures on other hosts are reported as warnings because some publishers block
automated requests.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
FILES = ["README.md", "SOURCES.md", "ACKNOWLEDGEMENTS.md", "docs/METHODOLOGY.md",
         "grc_ai/data/frameworks/iso27001_2022.yaml", "grc_ai/data/frameworks/nist_csf_2_0.yaml",
         "grc_ai/data/frameworks/soc2_tsc_2017.yaml"]
URL_RE = re.compile(r"https?://[^\s<>()\"'`|]+")
HEADERS = {"User-Agent": "Mozilla/5.0 (link check; ai-grc)"}


def main() -> int:
    urls = set()
    for f in FILES:
        p = ROOT / f
        if p.exists():
            urls |= {u.rstrip(".,;:*_") for u in URL_RE.findall(p.read_text(encoding="utf-8"))}
    hard_fail = 0
    for url in sorted(urls):
        if "github.io" in url:  # the project's own Pages site may not be published yet
            continue
        try:
            r = requests.get(url, headers=HEADERS, timeout=30, allow_redirects=True)
            code = r.status_code
        except requests.RequestException as exc:
            code = type(exc).__name__
        ok = isinstance(code, int) and code < 400
        # only a definitive "gone" on GitHub is a hard failure; rate limits and 5xx are transient
        github = "github.com" in url and code in (404, 410)
        tag = "ok  " if ok else ("FAIL" if github else "warn")
        print(f"{tag} {code} {url}")
        if not ok and github:
            hard_fail += 1
    return 1 if hard_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
