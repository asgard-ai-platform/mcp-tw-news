# mcp-tw-news

Taiwan news MCP server built on the Asgard MCP template.  
It aggregates RSS feeds across major TW media and exposes normalized MCP tools.

[繁體中文](README.zh-TW.md)

## Scope

- RSS aggregation only (no full-text indexing/search in MCP).
- Primary v1 sources: `cna`, `ettoday`, `storm`, `pts`, `udn`, `ttv`.
- Staged sources (disabled by default): `businessweekly`, `technews`, `trendforce`, `pchome_news`.
- Auth mode: `auth.none` (public feeds).

## Tools

- `list_sources()`
  - Output: `{ total, sources[] }`
  - Each source: `id`, `name`, `is_official`, `enabled`, `available_categories_count`
- `list_feeds(source_id?: str)`
  - Output: `{ total, feeds[] }`
  - Each feed: `feed_id`, `source_id`, `title`, `category`, `enabled`, `is_placeholder_url`
- `fetch_feed(feed_id: str, limit=20, force_refresh=false)`
  - Output: `{ feed_id, source_id, fetched_at, from_cache, limit, articles[] }`
  - Article: `article_id`, `source_id`, `feed_id`, `title`, `url`, `published_at`, `category`, `summary`, `metadata`
- `fetch_latest_news(source_ids?: list[str], categories?: list[str], since?: str, limit=50)`
  - Output: `{ total, limit, items[], errors[] }`
- `get_article(article_id: str)`
  - Output: `{ found, article? }`
- `get_feed_health(feed_id?: str)`
  - Output: `{ feeds[] }`
  - Health fields: `status`, `consecutive_failures`, `last_error`, `last_fetch_latency_ms`, `is_stale`, timestamps
- `refresh_sources(source_ids?: list[str])`
  - Output: `{ total, results[] }`

## Config

- Default catalog: `config/sources.default.yaml`
- Optional resolved catalog: `config/sources.resolved.yaml`
- Load order:
  1. `CONFIG_FILE` env override if provided
  2. `config/sources.resolved.yaml` if exists
  3. `config/sources.default.yaml`

Placeholder URLs like `__FILL_FROM_*__` are allowed; unresolved enabled feeds are skipped at runtime with explicit reason.

## Bootstrap placeholder resolution

Script: `scripts/bootstrap/resolve_feed_urls.py`

- Input: `config/sources.default.yaml`
- Output: `config/sources.resolved.yaml`
- Behavior:
  - Only updates known `feed_id`s
  - Does not create unknown feeds
  - Returns non-zero when enabled feeds remain unresolved

## Quick start

```bash
python3 -m venv .venv
./.venv/bin/pip install -e .
./.venv/bin/python3 scripts/auth/test_connection.py
./.venv/bin/python3 tests/test_all_tools.py
./.venv/bin/python3 mcp_server.py
```

## License

MIT — see [LICENSE](LICENSE).
