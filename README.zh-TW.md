# mcp-tw-news

台灣新聞 RSS 聚合 MCP 伺服器（基於 Asgard MCP template）。

[English](README.md)

## 範圍

- 僅做 RSS 聚合，不做全文索引/全文搜尋。
- v1 啟用來源：`cna`、`ettoday`、`storm`、`pts`、`udn`、`ttv`。
- 第二階段來源（預設停用）：`businessweekly`、`technews`、`trendforce`、`pchome_news`。
- 驗證模式：`auth.none`（公開 RSS）。

## 工具列表

- `list_sources()`
- `list_feeds(source_id?: str)`
- `fetch_feed(feed_id: str, limit=20, force_refresh=false)`
- `fetch_latest_news(source_ids?: list[str], categories?: list[str], since?: str, limit=50)`
- `get_article(article_id: str)`
- `get_feed_health(feed_id?: str)`
- `refresh_sources(source_ids?: list[str])`

## 設定檔

- 預設來源檔：`config/sources.default.yaml`
- 可選解析檔：`config/sources.resolved.yaml`
- 載入順序：
  1. `CONFIG_FILE`（若有指定）
  2. `config/sources.resolved.yaml`（若存在）
  3. `config/sources.default.yaml`

`__FILL_FROM_*__` placeholder 允許存在；若來源啟用但 URL 尚未解析，執行時會 skip 並回傳原因。

## Placeholder 解析腳本

`scripts/bootstrap/resolve_feed_urls.py`

- 讀入 `config/sources.default.yaml`
- 輸出 `config/sources.resolved.yaml`
- 僅更新已存在的 `feed_id`，不自動新增 feed
- 若啟用 feed 仍有 placeholder，會以非 0 結束碼回傳

## 快速開始

```bash
python3 -m venv .venv
./.venv/bin/pip install -e .
./.venv/bin/python3 scripts/auth/test_connection.py
./.venv/bin/python3 tests/test_all_tools.py
./.venv/bin/python3 mcp_server.py
```
