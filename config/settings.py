import os
from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

from auth.none import get_auth_headers

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "sources.default.yaml"
RESOLVED_CONFIG_PATH = PROJECT_ROOT / "config" / "sources.resolved.yaml"

PLACEHOLDER_PREFIX = "__FILL_FROM_"
LIMIT_MAX_FEED = 100
LIMIT_MAX_LATEST = 200
HEALTH_STALE_SEC = 3600
HEALTH_FAIL_WINDOW_SEC = 3600


def get_headers() -> dict[str, str]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    headers.update(get_auth_headers())
    return headers


def get_config_path() -> Path:
    env_config = os.getenv("CONFIG_FILE")
    if env_config:
        return Path(env_config).expanduser().resolve()
    if RESOLVED_CONFIG_PATH.exists():
        return RESOLVED_CONFIG_PATH
    return DEFAULT_CONFIG_PATH


def _is_placeholder(value: str) -> bool:
    return value.startswith(PLACEHOLDER_PREFIX) and value.endswith("__")


def _merge_with_defaults(defaults: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(defaults)
    merged.update(item)
    return merged


def load_source_catalog() -> dict[str, Any]:
    config_path = get_config_path()
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}

    required_top = ("version", "defaults", "sources")
    for key in required_top:
        if key not in raw:
            raise ValueError(f"Missing required top-level key: {key}")

    defaults = raw["defaults"]
    source_ids: set[str] = set()
    feed_ids: set[str] = set()
    normalized_sources: list[dict[str, Any]] = []

    for source in raw["sources"]:
        source = _merge_with_defaults(defaults, source)
        for key in ("id", "name", "feeds"):
            if key not in source:
                raise ValueError(f"Missing required source key: {key}")
        if source["id"] in source_ids:
            raise ValueError(f"Duplicated source id: {source['id']}")
        source_ids.add(source["id"])

        normalized_feeds: list[dict[str, Any]] = []
        for feed in source["feeds"]:
            feed = _merge_with_defaults(defaults, feed)
            for key in ("feed_id", "title", "category", "feed_url"):
                if key not in feed:
                    raise ValueError(f"Missing required feed key: {key}")
            if feed["feed_id"] in feed_ids:
                raise ValueError(f"Duplicated feed id: {feed['feed_id']}")
            feed_ids.add(feed["feed_id"])
            if feed.get("enabled", True) and _is_placeholder(feed["feed_url"]):
                feed["feed_url_unresolved"] = True
            normalized_feeds.append(feed)

        source["feeds"] = normalized_feeds
        normalized_sources.append(source)

    return {
        "version": raw["version"],
        "defaults": defaults,
        "sources": normalized_sources,
    }
