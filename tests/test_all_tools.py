#!/usr/bin/env python3
"""E2E test runner for all MCP tools.

Runs each tool with test parameters against the live API.
Requires valid credentials in environment variables.

Usage:
    python tests/test_all_tools.py
"""

import sys
import os
import asyncio
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import tool modules to trigger @mcp.tool() registration
import tools.news_tools  # noqa: F401

from app import mcp
from tools.news_tools import (
    fetch_feed,
    fetch_latest_news,
    get_article,
    get_feed_health,
    list_feeds,
    list_sources,
    refresh_sources,
)


results = []


def run_test(name: str, fn, **kwargs):
    """Run a single tool test and record the result.

    Args:
        name: Display name for the test.
        fn: Tool function to call.
        **kwargs: Arguments to pass to the tool function.
    """
    print(f"\n{'='*60}")
    print(f"TEST: {name}")
    print(f"{'='*60}")
    try:
        result = fn(**kwargs)
        print(f"  PASS")
        if isinstance(result, dict):
            for key, value in result.items():
                preview = str(value)
                if len(preview) > 100:
                    preview = preview[:100] + "..."
                print(f"    {key}: {preview}")
        results.append(("PASS", name))
    except Exception as e:
        print(f"  FAIL: {e}")
        traceback.print_exc()
        results.append(("FAIL", name))


def main():
    # Verify tool count
    tools_list = asyncio.run(mcp.list_tools())
    print(f"Registered tools: {len(tools_list)}")
    for tool in tools_list:
        print(f"  - {tool.name}: {tool.description[:80] if tool.description else 'no description'}")

    print(f"\n{'#'*60}")
    print(f"RUNNING E2E TESTS")
    print(f"{'#'*60}")

    # =========================================================================
    # TODO: Replace with your actual tool tests
    # =========================================================================

    run_test("list_sources", list_sources)
    run_test("list_feeds_all", list_feeds)
    run_test("list_feeds_cna", list_feeds, source_id="cna")
    run_test("fetch_feed", fetch_feed, feed_id="cna-politics", limit=5, force_refresh=False)
    run_test(
        "fetch_latest_news",
        fetch_latest_news,
        source_ids=["cna", "ettoday"],
        categories=["政治", "國際"],
        limit=10,
    )
    run_test("get_feed_health_all", get_feed_health)
    run_test("get_feed_health_one", get_feed_health, feed_id="cna-politics")
    run_test("refresh_sources", refresh_sources, source_ids=["cna"])

    article = fetch_feed(feed_id="cna-politics", limit=1)
    article_id = None
    if article.get("articles"):
        article_id = article["articles"][0]["article_id"]
    if article_id:
        run_test("get_article_found", get_article, article_id=article_id)
    run_test("get_article_not_found", get_article, article_id="missing-article-id")

    # =========================================================================
    # Summary
    # =========================================================================
    print(f"\n{'#'*60}")
    print(f"TEST SUMMARY")
    print(f"{'#'*60}")

    passed = sum(1 for status, _ in results if status == "PASS")
    failed = sum(1 for status, _ in results if status == "FAIL")

    for status, name in results:
        icon = "+" if status == "PASS" else "X"
        print(f"  [{icon}] {name}")

    print(f"\nTotal: {len(results)} | Passed: {passed} | Failed: {failed}")

    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
