#!/usr/bin/env python3
"""Test API connection and validate credentials.

Verifies that environment variables are set and the API is reachable.

Usage:
    python scripts/auth/test_connection.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from services.news_service import NewsService


def check_env_vars():
    """No auth required for this server."""
    print("Checking environment variables...")
    print("  OK: No required variables for auth.none.")
    return True


def check_connection():
    """Test feed connectivity with one lightweight source."""
    print("\nTesting feed connectivity...")
    try:
        service = NewsService()
        result = service.fetch_feed(feed_id="cna-politics", limit=1, force_refresh=False)
        if result.get("error"):
            print(f"  FAIL: {result['error']}")
            return False
        print(f"  OK: fetched {len(result.get('articles', []))} item(s) from cna-politics.")
        return True
    except TimeoutError:
        print("  FAIL: Connection timed out.")
        return False
    except Exception as e:
        print(f"  FAIL: {e}")
        return False


def main():
    print("=" * 50)
    print("MCP Server — Connection Test")
    print("=" * 50)

    env_ok = check_env_vars()
    if not env_ok:
        print("\nFix the missing environment variables and try again.")
        sys.exit(1)

    conn_ok = check_connection()
    if not conn_ok:
        print("\nConnection test failed.")
        sys.exit(1)

    print("\nAll checks passed. Ready to use.")


if __name__ == "__main__":
    main()
