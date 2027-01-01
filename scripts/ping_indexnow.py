#!/usr/bin/env python3
"""
Zero-dependency IndexNow ping script for phkalab.com.
Usage:
  python3 scripts/ping_indexnow.py        # Push high-priority URLs (home, 5 apps, 5 tools, 6 pillar guides, core guides)
  python3 scripts/ping_indexnow.py --all  # Push all URLs from dist/sitemap.xml
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY_FILE = ROOT / "indexnow_key.txt"
SITEMAP_FILE = ROOT / "dist" / "sitemap.xml"
HOST = "phkalab.com"
ENDPOINT = "https://api.indexnow.org/indexnow"

HIGH_PRIORITY_PREFIXES = (
    "https://phkalab.com/",
    "https://phkalab.com/zh/",
    "https://phkalab.com/dueswap/",
    "https://phkalab.com/zh/dueswap/",
    "https://phkalab.com/datemap/",
    "https://phkalab.com/zh/datemap/",
    "https://phkalab.com/oncehad/",
    "https://phkalab.com/zh/oncehad/",
    "https://phkalab.com/mistatlas/",
    "https://phkalab.com/zh/mistatlas/",
    "https://phkalab.com/cabinreel/",
    "https://phkalab.com/zh/cabinreel/",
    "https://phkalab.com/tools/",
    "https://phkalab.com/zh/tools/",
    "https://phkalab.com/guides/best-ios-26-4-carplay-video-apps-parked-nas/",
    "https://phkalab.com/zh/guides/best-ios-26-4-carplay-video-apps-parked-nas/",
    "https://phkalab.com/guides/best-fog-of-war-exploration-map-apps-ios/",
    "https://phkalab.com/zh/guides/best-fog-of-war-exploration-map-apps-ios/",
    "https://phkalab.com/guides/home-consumables-replacement-schedule-tracker-guide/",
    "https://phkalab.com/zh/guides/home-consumables-replacement-schedule-tracker-guide/",
)


def load_sitemap_urls() -> list[str]:
    if not SITEMAP_FILE.exists():
        raise FileNotFoundError(f"Missing {SITEMAP_FILE}. Run python3 build.py first.")
    tree = ET.parse(SITEMAP_FILE)
    root = tree.getroot()
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = [el.text.strip() for el in root.findall("sm:url/sm:loc", ns) if el.text]
    return list(dict.fromkeys(urls))


def select_urls(all_urls: list[str], push_all: bool) -> list[str]:
    if push_all:
        return all_urls
    selected: list[str] = []
    for u in all_urls:
        if u in HIGH_PRIORITY_PREFIXES or "/tools/" in u or u.endswith("/guides/"):
            selected.append(u)
    return list(dict.fromkeys(selected))


def main() -> int:
    parser = argparse.ArgumentParser(description="Submit phkalab.com URLs to IndexNow.")
    parser.add_argument("--all", action="store_true", help="Push every URL from dist/sitemap.xml")
    parser.add_argument("--dry-run", action="store_true", help="Print payload summary without sending HTTP request")
    args = parser.parse_args()

    key = KEY_FILE.read_text(encoding="utf-8").strip()
    if len(key) != 32:
        print(f"ERROR: indexnow_key.txt must contain a 32-char hex key, got {len(key)} chars.", file=sys.stderr)
        return 1

    all_urls = load_sitemap_urls()
    url_list = select_urls(all_urls, args.all)
    if not url_list:
        print("ERROR: No URLs selected to push.", file=sys.stderr)
        return 1

    if args.dry_run:
        print(f"[DRY RUN] keyLocation=https://{HOST}/{key}.txt | urls={len(url_list)}")
        return 0

    batch_size = 5000
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    total_submitted = 0
    for start in range(0, len(url_list), batch_size):
        batch = url_list[start : start + batch_size]
        payload = {
            "host": HOST,
            "key": key,
            "keyLocation": f"https://{HOST}/{key}.txt",
            "urlList": batch,
        }
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            ENDPOINT,
            data=data,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "User-Agent": "PHKA-Lab-IndexNow/1.0",
            },
            method="POST",
        )
        try:
            with opener.open(req, timeout=20) as resp:
                status = resp.status
                body = resp.read().decode("utf-8", errors="replace").strip()
        except urllib.error.HTTPError as exc:
            status = exc.code
            body = exc.read().decode("utf-8", errors="replace").strip()
        except Exception as exc:
            print(f"ERROR: IndexNow request failed: {exc}", file=sys.stderr)
            return 1

        total_submitted += len(batch)
        print(f"IndexNow POST -> {ENDPOINT} (batch {start // batch_size + 1})")
        print(f"  keyLocation: {payload['keyLocation']}")
        print(f"  URLs submitted: {len(batch)} (cumulative: {total_submitted}/{len(url_list)})")
        print(f"  HTTP status: {status}")
        if body:
            print(f"  Response: {body[:300]}")
        if status not in (200, 202):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
