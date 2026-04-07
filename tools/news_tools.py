from app import mcp
from services.news_service import NewsService

service = NewsService()


@mcp.tool()
def list_sources() -> dict:
    """列出所有已註冊媒體來源。"""
    return service.list_sources()


@mcp.tool()
def list_feeds(
    source_id: str | None = None,
) -> dict:
    """列出來源底下的 feed 與分類。"""
    return service.list_feeds(source_id=source_id)


@mcp.tool()
def fetch_feed(
    feed_id: str,
    limit: int = 20,
    force_refresh: bool = False,
) -> dict:
    """抓單一 feed 最新項目並回傳正規化後文章列表。"""
    return service.fetch_feed(feed_id=feed_id, limit=limit, force_refresh=force_refresh)


@mcp.tool()
def fetch_latest_news(
    source_ids: list[str] | None = None,
    categories: list[str] | None = None,
    since: str | None = None,
    limit: int = 50,
) -> dict:
    """跨來源聚合最新新聞。"""
    return service.fetch_latest_news(
        source_ids=source_ids,
        categories=categories,
        since=since,
        limit=limit,
    )


@mcp.tool()
def get_article(
    article_id: str,
) -> dict:
    """取得單篇新聞 metadata 與摘要，不抓全文。"""
    return service.get_article(article_id=article_id)


@mcp.tool()
def get_feed_health(
    feed_id: str | None = None,
) -> dict:
    """回報來源健康狀態。"""
    return service.get_feed_health(feed_id=feed_id)


@mcp.tool()
def refresh_sources(
    source_ids: list[str] | None = None,
) -> dict:
    """主動刷新快取，適合排程或人工觸發。"""
    return service.refresh_sources(source_ids=source_ids)

