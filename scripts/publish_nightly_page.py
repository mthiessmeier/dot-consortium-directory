#!/usr/bin/env python3
"""
Nightly page publisher for DOT Consortium Directory.
Pops the next queued state or guide page from data/page_queue.json, appends it to
data/publish_log.json, rebuilds docs/ (including index.html and sitemap.xml),
and prints a concise JSON summary. Supports --dry-run.
"""

import argparse
import datetime
import json
from pathlib import Path

from build_site import build_site, load_json

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
QUEUE_PATH = DATA_DIR / "page_queue.json"
LOG_PATH = DATA_DIR / "publish_log.json"


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish the next queued directory page.")
    parser.add_argument("--dry-run", action="store_true", help="Preview the next queued page without modifying files.")
    args = parser.parse_args()

    queue_data = load_json(QUEUE_PATH)
    log_data = load_json(LOG_PATH)
    queue = queue_data.get("queue", [])

    if not queue:
        print(json.dumps({"status": "empty", "message": "No remaining pages in data/page_queue.json."}, indent=2))
        return 0

    next_item = queue[0]

    if args.dry_run:
        print(json.dumps({
            "status": "dry_run",
            "next_page": next_item,
            "remaining_after_publish": len(queue) - 1,
            "already_published_via_nightly": len(log_data.get("entries", [])),
        }, indent=2))
        return 0

    published_item = dict(next_item)
    published_item["published_at"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    queue_data["queue"] = queue[1:]
    log_data.setdefault("entries", []).append(published_item)

    QUEUE_PATH.write_text(json.dumps(queue_data, indent=2) + "\n", encoding="utf-8")
    LOG_PATH.write_text(json.dumps(log_data, indent=2) + "\n", encoding="utf-8")

    build_summary = build_site()

    print(json.dumps({
        "status": "published",
        "published_page": published_item,
        "remaining_in_queue": len(queue_data["queue"]),
        "site_summary": build_summary,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
