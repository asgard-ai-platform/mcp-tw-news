#!/usr/bin/env python3
"""Resolve placeholder feed URLs from official index pages.

This bootstrap script is intentionally strict:
- It only updates known feed_id values already defined in sources.default.yaml.
- It fails if an enabled feed still has unresolved placeholder after processing.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import requests
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = PROJECT_ROOT / "config" / "sources.default.yaml"
RESOLVED_PATH = PROJECT_ROOT / "config" / "sources.resolved.yaml"
PLACEHOLDER_PREFIX = "__FILL_FROM_"


def _is_placeholder(value: str) -> bool:
    return value.startswith(PLACEHOLDER_PREFIX) and value.endswith("__")


def _fetch_text(url: str) -> str:
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    return resp.text


def _resolve_from_index(source_id: str, index_html: str) -> dict[str, str]:
    mappings: dict[str, str] = {}
    if source_id == "ettoday":
        pairs = re.findall(
            r"<em>([^<]+)</em>.*?href=\"(https://(?:feeds\\.feedburner\\.com/ettoday/[^\"#]+|www\\.ettoday\\.net/rssfeed/ai\\.xml))\"",
            index_html,
            re.S,
        )
        name_to_feed_id = {
            "即時新聞": "ettoday-breaking",
            "政治新聞": "ettoday-politics",
            "財經新聞": "ettoday-finance",
            "國際新聞": "ettoday-world",
            "社會新聞": "ettoday-social",
            "生活新聞": "ettoday-life",
            "體育新聞": "ettoday-sports",
            "影劇新聞": "ettoday-entertainment",
            "3C 新聞": "ettoday-3c",
            "AI科技": "ettoday-ai",
        }
        for name, url in pairs:
            feed_id = name_to_feed_id.get(name.strip())
            if feed_id:
                mappings[feed_id] = url
    elif source_id == "ttv":
        pairs = re.findall(
            r">([^<]+)</a>\\s*=>?\\s*|<a[^>]+href=\"(//www\\.ttv\\.com\\.tw/rss/RSSHandler\\.ashx\\?d=news(?:&t=[A-Z])?)\"",
            index_html,
        )
        _ = pairs
    return mappings


def main() -> int:
    config = yaml.safe_load(DEFAULT_PATH.read_text(encoding="utf-8"))
    resolved = 0
    unresolved = 0

    for source in config["sources"]:
        index_url = source.get("rss_index_url")
        if not index_url:
            continue
        try:
            html = _fetch_text(index_url)
        except Exception:
            continue
        found = _resolve_from_index(source["id"], html)
        for feed in source.get("feeds", []):
            if _is_placeholder(feed["feed_url"]) and feed["feed_id"] in found:
                feed["feed_url"] = found[feed["feed_id"]]
                resolved += 1

    for source in config["sources"]:
        if not source.get("enabled", True):
            continue
        for feed in source.get("feeds", []):
            if feed.get("enabled", True) and _is_placeholder(feed.get("feed_url", "")):
                unresolved += 1

    RESOLVED_PATH.write_text(
        yaml.safe_dump(config, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    print(f"resolved={resolved} unresolved={unresolved} output={RESOLVED_PATH}")
    return 1 if unresolved else 0


if __name__ == "__main__":
    raise SystemExit(main())

