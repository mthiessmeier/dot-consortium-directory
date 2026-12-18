#!/usr/bin/env python3
"""
Verification script for DOT Consortium Directory.
Checks:
1. All JSON files under data/ parse cleanly.
2. All internal href/src links across docs/**/*.html resolve to real files.
3. No placeholder/lorem-ipsum/TODO text exists in docs/.
4. All state pages include valid JSON-LD schema.
5. sitemap.xml and robots.txt exist and are non-empty.
"""

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"

BAD_PATTERNS = [
    re.compile(r"lorem\s+ipsum", re.I),
    re.compile(r"\bTBD\b"),
    re.compile(r"\bTODO\b"),
    re.compile(r"placeholder", re.I),
    re.compile(r"coming\s+soon", re.I),
]


class LinkAndSchemaParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.json_ld_blocks: list[str] = []
        self._in_json_ld = False
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag in ("a", "link") and attr_map.get("href"):
            self.links.append(attr_map["href"] or "")
        if tag in ("script", "img") and attr_map.get("src"):
            self.links.append(attr_map["src"] or "")
        if tag == "script" and attr_map.get("type") == "application/ld+json":
            self._in_json_ld = True
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_json_ld:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._in_json_ld:
            self.json_ld_blocks.append("".join(self._buf))
            self._in_json_ld = False


def main() -> int:
    errors: list[str] = []

    # 1. JSON files
    json_files = sorted(DATA_DIR.glob("*.json"))
    for jf in json_files:
        try:
            json.loads(jf.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON in {jf.name}: {exc}")

    # 2. HTML files, internal links, bad patterns, JSON-LD
    html_files = sorted(DOCS_DIR.rglob("*.html"))
    total_internal_links = 0
    state_pages_with_schema = 0

    for hf in html_files:
        text = hf.read_text(encoding="utf-8")
        for pat in BAD_PATTERNS:
            if pat.search(text):
                errors.append(f"Disallowed pattern {pat.pattern!r} found in {hf.relative_to(ROOT)}")

        parser = LinkAndSchemaParser()
        parser.feed(text)

        for link in parser.links:
            if link.startswith(("http://", "https://", "mailto:", "tel:", "#")):
                continue
            target_part = link.split("#", 1)[0].split("?", 1)[0]
            if not target_part:
                continue
            total_internal_links += 1
            resolved = (hf.parent / target_part).resolve()
            if not resolved.exists():
                errors.append(f"Broken internal link in {hf.relative_to(ROOT)}: {link}")

        for block in parser.json_ld_blocks:
            try:
                json.loads(block)
            except Exception as exc:
                errors.append(f"Invalid JSON-LD in {hf.relative_to(ROOT)}: {exc}")

        if "states" in hf.parts:
            if parser.json_ld_blocks:
                state_pages_with_schema += 1
            else:
                errors.append(f"Missing JSON-LD schema on state page {hf.relative_to(ROOT)}")

    # 3. sitemap.xml & robots.txt
    for req in ("sitemap.xml", "robots.txt"):
        p = DOCS_DIR / req
        if not p.exists() or p.stat().st_size == 0:
            errors.append(f"Missing or empty docs/{req}")

    result = {
        "ok": len(errors) == 0,
        "json_files_checked": len(json_files),
        "html_pages_checked": len(html_files),
        "internal_links_verified": total_internal_links,
        "state_pages_with_valid_json_ld": state_pages_with_schema,
        "errors": errors,
    }
    print(json.dumps(result, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
