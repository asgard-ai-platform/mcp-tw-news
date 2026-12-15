# MCP 台灣新聞

[![PyPI version](https://img.shields.io/pypi/v/mcp-tw-news)](https://pypi.org/project/mcp-tw-news/)
[![Python](https://img.shields.io/pypi/pyversions/mcp-tw-news)](https://pypi.org/project/mcp-tw-news/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![MCP](https://img.shields.io/badge/MCP-compatible-blue)](https://modelcontextprotocol.io/)
[![GitHub stars](https://img.shields.io/github/stars/asgard-ai-platform/mcp-tw-news)](https://github.com/asgard-ai-platform/mcp-tw-news/stargazers)
[![GitHub issues](https://img.shields.io/github/issues/asgard-ai-platform/mcp-tw-news)](https://github.com/asgard-ai-platform/mcp-tw-news/issues)
[![GitHub last commit](https://img.shields.io/github/last-commit/asgard-ai-platform/mcp-tw-news)](https://github.com/asgard-ai-platform/mcp-tw-news/commits/main)

台灣新聞 RSS 聚合 MCP 伺服器，透過 [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) 將正規化新聞資料暴露為 AI 可呼叫工具。

[English](README.md)

## 功能特色

- **七個 MCP 工具** — 來源/feed 探索、單一 feed 抓取、跨來源最新新聞聚合、文章查詢、feed 健康狀態、手動刷新
- **台灣 RSS 來源目錄** — v1 包含 `cna`、`ettoday`、`storm`、`pts`、`udn`、`ttv` 公開 feed；第二階段來源包含 `businessweekly`、`technews`、`trendforce`、`pchome_news`
- **stdio JSON-RPC 2.0** — 支援 Claude Desktop、Claude Code、Cursor 與其他 MCP client 的標準 MCP 傳輸協定
- **公開 feed 無需認證** — 使用 `auth.none`；內建公開 RSS 來源不需要 API key
- **正規化文章格式** — 每篇文章包含 `article_id`、來源/feed ID、分類、標題、URL、發布時間、摘要、語言與 metadata
- **記憶體快取與健康追蹤** — 遵守每個 feed 的 polling interval，並回報失敗次數、延遲、stale 狀態與最後成功抓取時間
- **可設定來源目錄** — 可載入 `config/sources.resolved.yaml`、`config/sources.default.yaml`，或透過 `CONFIG_FILE` 指定自訂 YAML

## 快速開始

### 安裝

本套件尚未發布至 PyPI，因此以下指令都是直接從 GitHub 安裝。

**環境需求**

- Python `3.10+`
- [`uv`](https://github.com/astral-sh/uv)（建議）或 `pip`
- 能連線到設定檔中的 RSS feed URL

#### 方式 1 — `uvx`（不安裝，按需執行）

```bash
uvx --from git+https://github.com/asgard-ai-platform/mcp-tw-news.git mcp-tw-news
```

#### 方式 2 — `pip` / `uv pip`

```bash
pip install git+https://github.com/asgard-ai-platform/mcp-tw-news.git
# or
uv pip install git+https://github.com/asgard-ai-platform/mcp-tw-news.git
```

安裝後可直接使用 `mcp-tw-news` 指令。

#### 方式 3 — 由原始碼安裝

```bash
git clone https://github.com/asgard-ai-platform/mcp-tw-news.git
cd mcp-tw-news
uv sync
uv run mcp-tw-news
```

若使用一般 `pip` 從原始碼啟動：

```bash
python3 -m venv .venv
./.venv/bin/pip install -e .
./.venv/bin/python3 mcp_server.py
```

伺服器透過 stdio 走 MCP 協定，依你的 client 加入設定：

### 搭配 Claude Code

加到專案 `.mcp.json`：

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

開發時若要從本機 checkout 啟動，可使用 repo 內 `.mcp.json` 的模式：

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

### 搭配 Claude Desktop

`~/Library/Application Support/Claude/claude_desktop_config.json`（macOS）
或 `%APPDATA%\Claude\claude_desktop_config.json`（Windows）：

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

### 搭配 Cursor

`~/.cursor/mcp.json`：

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

### 環境變數

| 變數 | 效果 |
|---|---|
| `CONFIG_FILE` | 可選，指定自訂來源目錄 YAML 的絕對路徑或支援 `~` 展開的路徑。未設定時，server 會優先使用 `config/sources.resolved.yaml`，若不存在則使用 `config/sources.default.yaml`。 |
| `PYTHONPATH` | 通常只在本機原始碼模式用 `python3 mcp_server.py` 啟動時需要；設為 repo root。 |

MCP server 是由 client（Claude Desktop、Claude Code、Cursor）啟動的，不是從你的 shell 啟動——所以在 `~/.zshrc`、`~/.bashrc` 裡 export 變數**不會**傳到 server。必須在 client 設定檔的 `env` 區塊設定：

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

依你用的 client 把上面的 `env` 加到對應設定檔（`claude_desktop_config.json`、`.mcp.json` 或 `~/.cursor/mcp.json`）。改完後重啟 client 才會生效。

### 來源目錄載入順序

來源目錄會依序載入：

1. `CONFIG_FILE` 環境變數指定檔案（若有）
2. `config/sources.resolved.yaml`（若存在）
3. `config/sources.default.yaml`

來源目錄允許保留 `__FILL_FROM_*__` 這類 placeholder feed URL。若啟用中的 feed 仍是 placeholder，工具執行時會跳過該 feed 並回傳 `skipped_reason: "feed_url_placeholder"`，不會讓整個請求失敗。

若要從預設目錄嘗試解析 placeholder URL：

```bash
uv run python scripts/bootstrap/resolve_feed_urls.py
```

此腳本會寫出 `config/sources.resolved.yaml`，只更新已知 `feed_id`，並在仍有啟用 feed 未解析時以非 0 exit code 結束。

## 工具（7）

| 工具 | 說明 |
|---|---|
| `list_sources` | 列出已註冊媒體來源。回傳 `total` 與 `sources[]`，每個來源包含 `id`、`name`、`enabled`、`is_official`、`available_categories_count`。 |
| `list_feeds` | 列出 feed，可用 `source_id` 篩選。回傳 `feed_id`、`source_id`、`source_name`、`title`、`category`、`enabled`、`is_placeholder_url`。 |
| `fetch_feed` | 依 `feed_id` 抓取單一 feed 的正規化文章。接受 `limit`（上限 100）與 `force_refresh`；回傳 `fetched_at`、`from_cache`、`limit` 與 `articles[]`。 |
| `fetch_latest_news` | 跨 feed 聚合最新文章。可用 `source_ids`、`categories`、`since`、`limit`（上限 200）篩選；依正規化 URL 去重，並回傳 `items[]` 與個別 feed 的 `errors[]`。 |
| `get_article` | 依 `article_id` 取得目前 server process 已看過的文章 metadata 與摘要。不抓取全文。 |
| `get_feed_health` | 回傳所有 feed 或單一 `feed_id` 的健康狀態，包含 `status`、`consecutive_failures`、`last_error`、延遲、時間戳與 `is_stale`。 |
| `refresh_sources` | 強制刷新 feed，可用 `source_ids` 限定來源。回傳每個 feed 的文章數、錯誤與 skip 原因。 |

## 工具使用範例

> **You：** 幫我看中央社跟 ETtoday 最新的台灣政治與國際新聞。

**AI call：** `tw-news - fetch_latest_news (MCP)(source_ids: ["cna", "ettoday"], categories: ["政治", "國際"], limit: 10)`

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

**Result：** AI 可以依來源與分類整理最新文章，並附上每則 RSS 原始連結。

> **You：** 幫我檢查中央社政治 feed 現在健不健康。

**AI call：** `tw-news - get_feed_health (MCP)(feed_id: "cna-politics")`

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

**Result：** AI 可以告訴你該 feed 目前是 healthy、degraded、down 或 stale。

> **You：** 列出所有設定好的來源與 feed，我想決定要查哪些分類。

**AI call：** `tw-news - list_sources (MCP)()` 接著 `tw-news - list_feeds (MCP)(source_id: "cna")`

```json
{
  "total": 10,
  "sources": [
    {"id": "cna", "name": "中央社", "enabled": true, "is_official": true, "available_categories_count": 11}
  ]
}
```

**Result：** 後續呼叫 fetch 類工具時，請使用回傳的 `source_id`、`feed_id` 與 `category` 原值。

## 專案結構

```text
mcp-tw-news/
├── app.py                              # FastMCP 單例
├── mcp_server.py                       # 入口（stdio 傳輸）
├── config/
│   ├── settings.py                     # 來源目錄載入、限制、placeholder 處理
│   └── sources.default.yaml            # 內建台灣 RSS 來源目錄
├── connectors/
│   └── rss_client.py                   # 使用 feedparser 的 RSS 抓取 helper
├── auth/
│   └── none.py                         # 無認證模組（公開 feed）
├── services/
│   └── news_service.py                 # 正規化、快取、聚合、健康追蹤
├── tools/
│   └── news_tools.py                   # MCP 工具定義
├── scripts/
│   ├── auth/test_connection.py         # 輕量 feed 連線檢查
│   └── bootstrap/resolve_feed_urls.py  # 可選來源目錄 placeholder 解析器
└── tests/
    └── test_all_tools.py               # 即時工具 smoke tests
```

## 開發

```bash
# 安裝依賴
uv sync

# 連線檢查（抓一個輕量中央社 feed）
uv run python scripts/auth/test_connection.py

# 本地啟動伺服器
uv run mcp-tw-news

# 執行即時工具 smoke tests
uv run python tests/test_all_tools.py

# 將 placeholder feed URL 解析到 config/sources.resolved.yaml
uv run python scripts/bootstrap/resolve_feed_urls.py
```

新增工具請見 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 授權

MIT License — 詳見 [LICENSE](LICENSE)。

## 資料來源與使用聲明

本專案聚合台灣新聞發布者公開可存取的 RSS feeds。它**不是任何新聞發布者的官方 API**，feed 可用性、分類、時間戳、摘要與 item 格式都可能在未通知的情況下變更。

> **請注意：** 本工具僅供個人研究、監測與臨時摘要使用。請遵守各新聞發布者的使用條款、robots/crawling 政策與 rate limit。Server 只回傳 RSS metadata 與摘要；不抓取或索引全文。
