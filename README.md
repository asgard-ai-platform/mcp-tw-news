# MCP Taiwan News

[![PyPI version](https://img.shields.io/pypi/v/mcp-tw-news)](https://pypi.org/project/mcp-tw-news/)
[![Python](https://img.shields.io/pypi/pyversions/mcp-tw-news)](https://pypi.org/project/mcp-tw-news/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![GitHub stars](https://img.shields.io/github/stars/asgard-ai-platform/mcp-tw-news)](https://github.com/asgard-ai-platform/mcp-tw-news/stargazers)
[![GitHub issues](https://img.shields.io/github/issues/asgard-ai-platform/mcp-tw-news)](https://github.com/asgard-ai-platform/mcp-tw-news/issues)
[![GitHub last commit](https://img.shields.io/github/last-commit/asgard-ai-platform/mcp-tw-news)](https://github.com/asgard-ai-platform/mcp-tw-news/commits/main)
[![MCP](https://img.shields.io/badge/MCP-compatible-blue)](https://modelcontextprotocol.io/)

[繁體中文](README.zh-TW.md)

An MCP server for aggregating Taiwan news RSS feeds, exposing normalized AI-callable tools over [Model Context Protocol (MCP)](https://modelcontextprotocol.io/).

## What This Does

- **Seven MCP tools** — source/feed discovery, single-feed fetch, cross-source latest-news aggregation, article lookup, feed health, and manual refresh
- **Taiwan RSS catalog** — v1 includes public feeds from `cna`, `ettoday`, `storm`, `pts`, `udn`, and `ttv`; staged sources include `businessweekly`, `technews`, `trendforce`, and `pchome_news`
- **stdio JSON-RPC 2.0** — standard MCP transport protocol for Claude Desktop, Claude Code, Cursor, and other MCP clients
- **No-auth public feeds** — uses `auth.none`; no API key is required for the bundled public RSS sources
- **Normalized article shape** — each article includes `article_id`, source/feed IDs, category, title, URL, published timestamp, summary, language, and metadata
- **In-memory cache and health tracking** — respects per-feed polling intervals and reports failures, latency, stale status, and last successful fetch time
- **Configurable catalog** — load `config/sources.resolved.yaml`, `config/sources.default.yaml`, or a custom YAML file via `CONFIG_FILE`

## Quick Start

### Install

This package is not yet published on PyPI, so the commands below install directly from GitHub.

**Requirements**

- Python `3.10+`
- One of: [`uv`](https://github.com/astral-sh/uv) (recommended) or `pip`
- Network access to the configured RSS feed URLs

#### Option 1 — `uvx` (no install, runs on demand)

```bash
uvx --from git+https://github.com/asgard-ai-platform/mcp-tw-news.git mcp-tw-news
```

#### Option 2 — `pip` / `uv pip`

```bash
pip install git+https://github.com/asgard-ai-platform/mcp-tw-news.git
# or
uv pip install git+https://github.com/asgard-ai-platform/mcp-tw-news.git
```

After install, the `mcp-tw-news` console script is available.

#### Option 3 — From source

```bash
git clone https://github.com/asgard-ai-platform/mcp-tw-news.git
cd mcp-tw-news
uv sync
uv run mcp-tw-news
```

If you use plain `pip` from source:

```bash
python3 -m venv .venv
./.venv/bin/pip install -e .
./.venv/bin/python3 mcp_server.py
```

The server speaks MCP over stdio. Add it to your client of choice:

### Use with Claude Code

Add to your project's `.mcp.json`:

```json
{
  "mcpServers": {
    "tw-news": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/asgard-ai-platform/mcp-tw-news.git", "mcp-tw-news"]
    }
  }
}
```

When running from a local checkout during development, you can use the repository's `.mcp.json` pattern:

```json
{
  "mcpServers": {
    "tw-news": {
      "command": "python3",
      "args": ["mcp_server.py"],
      "cwd": "/absolute/path/to/mcp-tw-news",
      "env": {
        "PYTHONPATH": "/absolute/path/to/mcp-tw-news"
      }
    }
  }
}
```

### Use with Claude Desktop

`~/Library/Application Support/Claude/claude_desktop_config.json` (macOS)
or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "tw-news": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/asgard-ai-platform/mcp-tw-news.git", "mcp-tw-news"]
    }
  }
}
```

### Use with Cursor

`~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "tw-news": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/asgard-ai-platform/mcp-tw-news.git", "mcp-tw-news"]
    }
  }
}
```

### Environment Variables

| Variable | Effect |
|---|---|
| `CONFIG_FILE` | Optional absolute or `~`-expanded path to a custom source catalog YAML. If unset, the server uses `config/sources.resolved.yaml` when present, otherwise `config/sources.default.yaml`. |
| `PYTHONPATH` | Usually only needed for local-source MCP configs that launch `python3 mcp_server.py`; set it to the repository root. |

MCP servers are launched by the MCP client (Claude Desktop, Claude Code, Cursor), not by your shell — exporting a variable in `~/.zshrc` or `~/.bashrc` **will not** reach the server. Set variables in the client config's `env` block:

```json
{
  "mcpServers": {
    "tw-news": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/asgard-ai-platform/mcp-tw-news.git", "mcp-tw-news"],
      "env": {
        "CONFIG_FILE": "/absolute/path/to/sources.resolved.yaml"
      }
    }
  }
}
```

Apply this to whichever client config you use (`claude_desktop_config.json`, `.mcp.json`, or `~/.cursor/mcp.json`). Restart the client after editing.

### Source Catalog Resolution

The source catalog is loaded in this order:

1. `CONFIG_FILE` env override, if provided
2. `config/sources.resolved.yaml`, if it exists
3. `config/sources.default.yaml`

Placeholder feed URLs such as `__FILL_FROM_*__` are allowed in catalog files. If an enabled feed still has a placeholder URL, the tool skips it at runtime and returns `skipped_reason: "feed_url_placeholder"` instead of failing the entire request.

To bootstrap resolved URLs from the default catalog:

```bash
uv run python scripts/bootstrap/resolve_feed_urls.py
```

The script writes `config/sources.resolved.yaml`, only updates known `feed_id`s, and exits non-zero if enabled feeds remain unresolved.

## Tools (7)

| Tool | Description |
|---|---|
| `list_sources` | List registered media sources. Returns `total` and `sources[]` with `id`, `name`, `enabled`, `is_official`, and `available_categories_count`. |
| `list_feeds` | List feeds, optionally filtered by `source_id`. Returns `feed_id`, `source_id`, `source_name`, `title`, `category`, `enabled`, and `is_placeholder_url`. |
| `fetch_feed` | Fetch normalized articles from one feed by `feed_id`. Accepts `limit` (capped at 100) and `force_refresh`; returns `fetched_at`, `from_cache`, `limit`, and `articles[]`. |
| `fetch_latest_news` | Aggregate latest articles across feeds. Optional filters: `source_ids`, `categories`, `since`, and `limit` (capped at 200). Deduplicates by normalized URL and returns `items[]` plus per-feed `errors[]`. |
| `get_article` | Return metadata and summary for an article already seen in the current server process by `article_id`. This does not fetch full article text. |
| `get_feed_health` | Return feed health for all feeds or one `feed_id`, including `status`, `consecutive_failures`, `last_error`, latency, timestamps, and `is_stale`. |
| `refresh_sources` | Force-refresh feeds, optionally limited to `source_ids`. Returns per-feed counts, errors, and skip reasons. |

## Example Tool Usage

> **You:** Show me the latest Taiwan politics and international news from CNA and ETtoday.

**AI call:** `tw-news - fetch_latest_news (MCP)(source_ids: ["cna", "ettoday"], categories: ["政治", "國際"], limit: 10)`

```json
{
  "total": 10,
  "limit": 10,
  "items": [
    {
      "article_id": "6d5e9f3b6a2c4d1e8f0a12b3",
      "source_id": "cna",
      "source_name": "中央社",
      "feed_id": "cna-politics",
      "category": "政治",
      "title": "...",
      "url": "https://www.cna.com.tw/...",
      "published_at": "2026-05-11T12:30:00+00:00",
      "summary": "...",
      "language": "zh-TW",
      "metadata": {"author": null, "tags": []}
    }
  ],
  "errors": []
}
```

**Result:** The assistant can summarize the latest matching articles, grouped by source and category, and cite each original RSS URL.

> **You:** Check whether the CNA politics feed is healthy.

**AI call:** `tw-news - get_feed_health (MCP)(feed_id: "cna-politics")`

```json
{
  "feeds": [
    {
      "feed_id": "cna-politics",
      "source_id": "cna",
      "status": "healthy",
      "consecutive_failures": 0,
      "last_error": null,
      "last_fetch_latency_ms": 842,
      "last_fetched_at": "2026-05-11T12:31:04+00:00",
      "last_success_at": "2026-05-11T12:31:04+00:00",
      "is_stale": false
    }
  ]
}
```

**Result:** The assistant can tell you whether the feed is currently healthy, degraded, down, or stale.

> **You:** List all configured sources and feeds so I can decide which categories to query.

**AI call:** `tw-news - list_sources (MCP)()` then `tw-news - list_feeds (MCP)(source_id: "cna")`

```json
{
  "total": 10,
  "sources": [
    {"id": "cna", "name": "中央社", "enabled": true, "is_official": true, "available_categories_count": 11}
  ]
}
```

**Result:** Use the returned `source_id`, `feed_id`, and `category` values exactly as shown when calling fetch tools.

## Project Structure

```text
mcp-tw-news/
├── app.py                              # FastMCP singleton
├── mcp_server.py                       # Entry point (stdio transport)
├── config/
│   ├── settings.py                     # Catalog loading, limits, placeholder handling
│   └── sources.default.yaml            # Bundled Taiwan RSS source catalog
├── connectors/
│   └── rss_client.py                   # RSS fetch helper using feedparser
├── auth/
│   └── none.py                         # No-op auth module (public feeds)
├── services/
│   └── news_service.py                 # Normalization, cache, aggregation, health tracking
├── tools/
│   └── news_tools.py                   # MCP tool definitions
├── scripts/
│   ├── auth/test_connection.py         # Lightweight feed connectivity check
│   └── bootstrap/resolve_feed_urls.py  # Optional catalog placeholder resolver
└── tests/
    └── test_all_tools.py               # Live tool smoke tests
```

## Development

```bash
# Setup
uv sync

# Connection check (fetches one lightweight CNA feed)
uv run python scripts/auth/test_connection.py

# Run server locally
uv run mcp-tw-news

# Run live tool smoke tests
uv run python tests/test_all_tools.py

# Resolve placeholder feed URLs into config/sources.resolved.yaml
uv run python scripts/bootstrap/resolve_feed_urls.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for adding new tools.

## License

MIT License — see [LICENSE](LICENSE) for details.

## Data Source & Disclaimer

This project aggregates publicly reachable RSS feeds from Taiwan news publishers. It is **not an official API** for any publisher, and feed availability, categories, timestamps, summaries, and item formats may change without notice.

> **Please note:** This tool is intended for personal research, monitoring, and ad-hoc summarization. Respect each publisher's terms of use, robots/crawling policies, and rate limits. The server returns RSS metadata and summaries only; it does not fetch or index full article text.
