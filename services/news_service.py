from __future__ import annotations

import hashlib
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlparse

from connectors.rss_client import FeedError, fetch_feed
from config.settings import HEALTH_STALE_SEC, LIMIT_MAX_FEED, LIMIT_MAX_LATEST, load_source_catalog


def _iso_utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return parsedate_to_datetime(value)
    except Exception:
        pass
    try:
        return datetime.fromisoformat(value)
    except Exception:
        return None


def _normalize_url(url: str | None) -> str:
    if not url:
        return ""
    parsed = urlparse(url.strip())
    if not parsed.scheme:
        return url.strip()
    normalized = parsed._replace(fragment="", query=parsed.query).geturl()
    return normalized.rstrip("/")


def _make_article_id(source_id: str, key: str, published_at: str | None) -> str:
    raw = f"{source_id}|{key}|{published_at or ''}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


@dataclass
class FeedHealth:
    feed_id: str
    source_id: str
    consecutive_failures: int = 0
    last_error: str | None = None
    last_fetch_latency_ms: int | None = None
    last_fetched_at: float | None = None
    last_success_at: float | None = None

    def to_dict(self) -> dict[str, Any]:
        now = time.time()
        is_stale = False
        if self.last_success_at:
            is_stale = now - self.last_success_at > HEALTH_STALE_SEC
        status = "healthy"
        if self.consecutive_failures > 0:
            status = "degraded"
        if self.consecutive_failures >= 3 or is_stale:
            status = "down"
        return {
            "feed_id": self.feed_id,
            "source_id": self.source_id,
            "status": status,
            "consecutive_failures": self.consecutive_failures,
            "last_error": self.last_error,
            "last_fetch_latency_ms": self.last_fetch_latency_ms,
            "last_fetched_at": _iso_utc(datetime.fromtimestamp(self.last_fetched_at, tz=timezone.utc))
            if self.last_fetched_at
            else None,
            "last_success_at": _iso_utc(datetime.fromtimestamp(self.last_success_at, tz=timezone.utc))
            if self.last_success_at
            else None,
            "is_stale": is_stale,
        }


class NewsService:
    def __init__(self) -> None:
        catalog = load_source_catalog()
        self.sources = catalog["sources"]
        self.source_by_id = {s["id"]: s for s in self.sources}
        self.feed_by_id: dict[str, dict[str, Any]] = {}
        self.health_by_feed: dict[str, FeedHealth] = {}
        self.article_by_id: dict[str, dict[str, Any]] = {}
        self.cache_by_feed: dict[str, dict[str, Any]] = {}
        self._lock = threading.RLock()

        for source in self.sources:
            for feed in source["feeds"]:
                feed_copy = dict(feed)
                feed_copy["source_id"] = source["id"]
                self.feed_by_id[feed["feed_id"]] = feed_copy
                self.health_by_feed[feed["feed_id"]] = FeedHealth(
                    feed_id=feed["feed_id"],
                    source_id=source["id"],
                )

    def list_sources(self) -> dict[str, Any]:
        items = []
        for source in self.sources:
            enabled_feeds = [f for f in source["feeds"] if f.get("enabled", True)]
            categories = {f.get("category", "") for f in enabled_feeds}
            items.append(
                {
                    "id": source["id"],
                    "name": source["name"],
                    "enabled": bool(source.get("enabled", True)),
                    "is_official": bool(source.get("is_official", False)),
                    "available_categories_count": len([c for c in categories if c]),
                }
            )
        return {"total": len(items), "sources": items}

    def list_feeds(self, source_id: str | None = None) -> dict[str, Any]:
        feeds = []
        for source in self.sources:
            if source_id and source["id"] != source_id:
                continue
            for feed in source["feeds"]:
                feeds.append(
                    {
                        "feed_id": feed["feed_id"],
                        "source_id": source["id"],
                        "source_name": source["name"],
                        "title": feed["title"],
                        "category": feed["category"],
                        "enabled": bool(feed.get("enabled", True)) and bool(source.get("enabled", True)),
                        "is_placeholder_url": bool(feed.get("feed_url_unresolved", False)),
                    }
                )
        return {"total": len(feeds), "feeds": feeds}

    def _entry_to_article(self, source: dict[str, Any], feed: dict[str, Any], entry: Any) -> dict[str, Any]:
        title = getattr(entry, "title", "") or ""
        link = getattr(entry, "link", "") or ""
        summary = getattr(entry, "summary", "") or getattr(entry, "description", "") or ""
        published_dt = None
        if getattr(entry, "published_parsed", None):
            published_dt = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
        elif getattr(entry, "updated_parsed", None):
            published_dt = datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
        else:
            published_dt = _parse_time(getattr(entry, "published", None) or getattr(entry, "updated", None))
        published_at = _iso_utc(published_dt)
        guid = getattr(entry, "id", None) or getattr(entry, "guid", None) or link or title
        article_id = _make_article_id(source["id"], _normalize_url(guid), published_at)
        article = {
            "article_id": article_id,
            "source_id": source["id"],
            "source_name": source["name"],
            "feed_id": feed["feed_id"],
            "category": feed.get("category"),
            "title": title,
            "url": link,
            "published_at": published_at,
            "summary": summary,
            "language": source.get("language", "zh-TW"),
            "metadata": {
                "author": getattr(entry, "author", None),
                "tags": [tag.term for tag in getattr(entry, "tags", [])],
            },
        }
        return article

    def _update_health_success(self, feed_id: str, latency_ms: int) -> None:
        health = self.health_by_feed[feed_id]
        now = time.time()
        health.consecutive_failures = 0
        health.last_error = None
        health.last_fetch_latency_ms = latency_ms
        health.last_fetched_at = now
        health.last_success_at = now

    def _update_health_failure(self, feed_id: str, error: str, latency_ms: int | None = None) -> None:
        health = self.health_by_feed[feed_id]
        health.consecutive_failures += 1
        health.last_error = error
        health.last_fetch_latency_ms = latency_ms
        health.last_fetched_at = time.time()

    def _fetch_feed_articles(self, feed_id: str, limit: int, force_refresh: bool) -> dict[str, Any]:
        if feed_id not in self.feed_by_id:
            raise ValueError(f"Unknown feed_id: {feed_id}")

        feed = self.feed_by_id[feed_id]
        source = self.source_by_id[feed["source_id"]]
        if not source.get("enabled", True) or not feed.get("enabled", True):
            return {"feed_id": feed_id, "articles": [], "skipped_reason": "feed_or_source_disabled"}
        if feed.get("feed_url_unresolved", False):
            return {"feed_id": feed_id, "articles": [], "skipped_reason": "feed_url_placeholder"}

        now = time.time()
        ttl = int(feed.get("poll_interval_sec") or source.get("poll_interval_sec", 900))
        cached = self.cache_by_feed.get(feed_id)
        if cached and not force_refresh and (now - cached["fetched_at"] <= ttl):
            return {
                "feed_id": feed_id,
                "source_id": source["id"],
                "fetched_at": cached["fetched_at_iso"],
                "from_cache": True,
                "articles": cached["articles"][:limit],
            }

        started = time.perf_counter()
        try:
            parsed = fetch_feed(feed["feed_url"], timeout=int(feed.get("timeout_sec", source.get("timeout_sec", 15))))
            articles = [self._entry_to_article(source, feed, e) for e in parsed.entries[:limit]]
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            self._update_health_success(feed_id, elapsed_ms)

            fetched_at = time.time()
            fetched_at_iso = _iso_utc(datetime.fromtimestamp(fetched_at, tz=timezone.utc))
            self.cache_by_feed[feed_id] = {
                "fetched_at": fetched_at,
                "fetched_at_iso": fetched_at_iso,
                "articles": articles,
            }
            for article in articles:
                self.article_by_id[article["article_id"]] = article

            return {
                "feed_id": feed_id,
                "source_id": source["id"],
                "fetched_at": fetched_at_iso,
                "from_cache": False,
                "articles": articles,
            }
        except FeedError as exc:
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            self._update_health_failure(feed_id, str(exc), elapsed_ms)
            return {
                "feed_id": feed_id,
                "source_id": source["id"],
                "articles": [],
                "error": str(exc),
            }

    def fetch_feed(self, feed_id: str, limit: int = 20, force_refresh: bool = False) -> dict[str, Any]:
        safe_limit = max(1, min(limit, LIMIT_MAX_FEED))
        with self._lock:
            result = self._fetch_feed_articles(feed_id, safe_limit, force_refresh)
            result["limit"] = safe_limit
            return result

    def fetch_latest_news(
        self,
        source_ids: list[str] | None = None,
        categories: list[str] | None = None,
        since: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, LIMIT_MAX_LATEST))
        since_dt = _parse_time(since) if since else None
        source_filter = set(source_ids) if source_ids else None
        category_filter = set(categories) if categories else None

        candidate_feeds = []
        for feed_id, feed in self.feed_by_id.items():
            if source_filter and feed["source_id"] not in source_filter:
                continue
            if category_filter and feed.get("category") not in category_filter:
                continue
            candidate_feeds.append(feed_id)

        merged: list[dict[str, Any]] = []
        seen_keys: set[str] = set()
        fetch_errors = []

        with self._lock:
            for feed_id in candidate_feeds:
                result = self._fetch_feed_articles(feed_id, min(safe_limit, LIMIT_MAX_FEED), False)
                if result.get("error"):
                    fetch_errors.append({"feed_id": feed_id, "error": result["error"]})
                    continue
                for article in result["articles"]:
                    dt = _parse_time(article.get("published_at"))
                    if since_dt and dt and dt < since_dt:
                        continue
                    dedup_key = _normalize_url(article.get("url")) or article["article_id"]
                    if dedup_key in seen_keys:
                        continue
                    seen_keys.add(dedup_key)
                    merged.append(article)

        merged.sort(key=lambda x: x.get("published_at") or "", reverse=True)
        merged = merged[:safe_limit]
        return {
            "total": len(merged),
            "limit": safe_limit,
            "items": merged,
            "errors": fetch_errors,
        }

    def get_article(self, article_id: str) -> dict[str, Any]:
        article = self.article_by_id.get(article_id)
        if article:
            return {"found": True, "article": article}
        return {"found": False, "article_id": article_id}

    def get_feed_health(self, feed_id: str | None = None) -> dict[str, Any]:
        with self._lock:
            if feed_id:
                if feed_id not in self.health_by_feed:
                    raise ValueError(f"Unknown feed_id: {feed_id}")
                return {"feeds": [self.health_by_feed[feed_id].to_dict()]}
            return {"feeds": [h.to_dict() for h in self.health_by_feed.values()]}

    def refresh_sources(self, source_ids: list[str] | None = None) -> dict[str, Any]:
        with self._lock:
            targets = []
            for feed_id, feed in self.feed_by_id.items():
                if source_ids and feed["source_id"] not in source_ids:
                    continue
                targets.append(feed_id)

            refreshed = []
            for feed_id in targets:
                result = self._fetch_feed_articles(feed_id, LIMIT_MAX_FEED, True)
                refreshed.append(
                    {
                        "feed_id": feed_id,
                        "source_id": self.feed_by_id[feed_id]["source_id"],
                        "count": len(result.get("articles", [])),
                        "error": result.get("error"),
                        "skipped_reason": result.get("skipped_reason"),
                    }
                )
            return {"total": len(refreshed), "results": refreshed}

