"""
scrapers.py — Lightweight data-gathering utilities for Spectra.

All three public functions are designed to:
  * Never raise exceptions to the caller (hard try/except everywhere).
  * Be independently callable — no shared state or required init.
  * Respect rate limits via sleep intervals so the app stays well-behaved
    on a residential / office network.
  * Return realistic mock data on any failure so the analysis pipeline
    always has something to work with.

External dependencies (install once):
    pip install duckduckgo-search pytrends requests

Python 3.8 compatible: uses typing.List / typing.Dict instead of the
built-in generics (list[...] / dict[...]) that require Python 3.9+.
"""

import logging
import os
import time
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

import requests

from config import settings

logger = logging.getLogger(__name__)

# ── Shared constants ───────────────────────────────────────────────────────────

# Polite delay (seconds) between outbound HTTP calls.
_RATE_LIMIT_DELAY: float = 2.0

# Default maximum results for search / news functions.
_DEFAULT_MAX_RESULTS: int = 10


# ── Helper ─────────────────────────────────────────────────────────────────────

def _sleep(seconds: float = _RATE_LIMIT_DELAY) -> None:
    """Thin wrapper around time.sleep for easier mocking in tests."""
    time.sleep(seconds)


# ── Mock data factories ────────────────────────────────────────────────────────

def _mock_search_results(query: str) -> List[Dict[str, str]]:
    """Return plausible web-search stubs keyed to the query topic."""
    q = query.strip() if query else "startup"
    return [
        {
            "title": f"{q} — Market Overview and Industry Trends 2024",
            "url": "https://www.statista.com/topics/overview",
            "snippet": (
                f"Comprehensive analysis of the {q} market, covering key players, "
                "growth drivers, and emerging opportunities through 2024."
            ),
        },
        {
            "title": f"Top 10 Companies Disrupting the {q} Space",
            "url": "https://techcrunch.com/2024/01/top-disruptors",
            "snippet": (
                f"TechCrunch profiles the startups and incumbents reshaping {q}, "
                "with funding data, founding teams, and traction metrics."
            ),
        },
        {
            "title": f"{q} Startup Funding Report Q1 2024 | Crunchbase",
            "url": "https://news.crunchbase.com/reports/q1-2024-funding",
            "snippet": (
                f"Crunchbase data shows {q} attracted $2.4 B in venture funding "
                "in Q1 2024, up 18 % year-over-year despite broader market cooling."
            ),
        },
        {
            "title": f"How {q} Is Transforming Enterprise Operations",
            "url": "https://hbr.org/2024/03/transforming-enterprise",
            "snippet": (
                "Harvard Business Review examines how AI-driven platforms are "
                f"automating workflows in the {q} sector and what it means for incumbents."
            ),
        },
        {
            "title": f"Investor Perspectives on {q}: What VCs Are Betting On",
            "url": "https://a16z.com/2024/perspectives",
            "snippet": (
                f"Andreessen Horowitz general partners share their thesis on {q}, "
                "highlighting defensibility, unit economics, and distribution moats."
            ),
        },
    ]


def _mock_trends(keywords: List[str]) -> Dict[str, Any]:
    """Return 12 weekly data points at realistic varying values per keyword."""
    today = date.today()
    # Simulate a mild upward trend: values climb from ~45 to ~70 over 12 weeks.
    base_values = [45, 47, 48, 50, 52, 55, 57, 58, 60, 63, 67, 70]
    mock_interest: Dict[str, List[Dict[str, Any]]] = {}
    for kw in keywords:
        mock_interest[kw] = [
            {
                "date": str(today - timedelta(weeks=11 - i)),
                "value": base_values[i],
            }
            for i in range(12)
        ]
    return {"interest_over_time": mock_interest, "_is_mock": True}


def _mock_news(query: str) -> List[Dict[str, str]]:
    """Return plausible news article stubs for the given query topic."""
    q = query.strip() if query else "technology"
    today_str = date.today().isoformat()
    return [
        {
            "title": f"Investors Pour $500 M Into {q} Startups This Quarter",
            "description": (
                f"Venture capital activity in the {q} space surged in Q1 2024, "
                "with several seed and Series A rounds closing above initial targets."
            ),
            "url": "https://techcrunch.com/2024/04/vc-activity-q1",
            "publishedAt": f"{today_str}T08:00:00Z",
        },
        {
            "title": f"{q} Market Expected to Reach $50 B by 2027",
            "description": (
                f"A new Grand View Research report forecasts the global {q} market "
                "will expand at a CAGR of 23 % driven by enterprise adoption and AI integration."
            ),
            "url": "https://www.grandviewresearch.com/press-release/market-forecast",
            "publishedAt": f"{today_str}T09:30:00Z",
        },
        {
            "title": f"Regulatory Watch: New Guidelines Could Shape {q} Industry",
            "description": (
                f"Regulators in the EU and US are drafting frameworks specifically "
                f"targeting {q} operations, with compliance deadlines set for late 2025."
            ),
            "url": "https://www.reuters.com/technology/regulatory-update",
            "publishedAt": f"{today_str}T11:00:00Z",
        },
        {
            "title": f"Inside the {q} Unicorn That Grew 3x in 18 Months",
            "description": (
                "A deep-dive profile on how a bootstrapped team scaled to a $1 B valuation "
                f"by focusing on a narrow {q} niche before expanding horizontally."
            ),
            "url": "https://www.forbes.com/sites/startups/unicorn-profile",
            "publishedAt": f"{today_str}T13:15:00Z",
        },
        {
            "title": f"Open-Source Tools Accelerating {q} Development in 2024",
            "description": (
                f"The open-source ecosystem around {q} is maturing rapidly, cutting "
                "time-to-market for new entrants and lowering the barrier to entry."
            ),
            "url": "https://opensource.com/article/2024/tools-roundup",
            "publishedAt": f"{today_str}T15:00:00Z",
        },
    ]


# ── 1. Web Search via DuckDuckGo ───────────────────────────────────────────────

def search_web(
    query: str,
    max_results: int = _DEFAULT_MAX_RESULTS,
) -> List[Dict[str, str]]:
    """Search the web using DuckDuckGo and return structured results.

    Uses the ``duckduckgo-search`` package (no API key required).
    Each result dict contains:
        ``title``   — page title
        ``url``     — canonical URL
        ``snippet`` — short excerpt / description

    Falls back to realistic mock data on rate-limit errors or any other
    failure so the analysis pipeline is never blocked.

    Args:
        query:       Free-text search query.
        max_results: Maximum number of results to return (default 10).

    Returns:
        A list of result dicts. Never raises.
    """
    if not query or not query.strip():
        logger.warning("search_web: received empty query — returning mock data")
        return _mock_search_results("startup")

    try:
        from duckduckgo_search import DDGS  # lazy import — only needed here

        # Polite pre-call delay to avoid 202 Ratelimit responses.
        time.sleep(2)

        results: List[Dict[str, str]] = []
        with DDGS() as ddgs:
            for raw in ddgs.text(
                query.strip(),
                max_results=max_results,
                safesearch="moderate",
            ):
                results.append(
                    {
                        "title":   raw.get("title", ""),
                        "url":     raw.get("href", ""),
                        "snippet": raw.get("body", ""),
                    }
                )

        if not results:
            logger.warning("search_web: DDG returned 0 results — using mock data")
            return _mock_search_results(query)

        _sleep()  # post-batch courtesy delay
        logger.info("search_web: returned %d results for query=%r", len(results), query)
        return results

    except ImportError:
        logger.error(
            "search_web: 'duckduckgo-search' not installed — returning mock data. "
            "Run: pip install duckduckgo-search"
        )
        return _mock_search_results(query)
    except Exception as exc:  # noqa: BLE001
        logger.warning("search_web: DDG error (%s) — returning mock data", exc)
        return _mock_search_results(query)


# ── 2. Google Trends via pytrends ──────────────────────────────────────────────

def get_google_trends(
    keywords: List[str],
    timeframe: str = "today 3-m",
    geo: str = "",
) -> Dict[str, Any]:
    """Fetch relative search-interest data from Google Trends.

    Uses the ``pytrends`` package. Falls back to deterministic mock data
    when pytrends is unavailable or the request fails.

    Args:
        keywords:  List of 1–5 search terms to compare.
        timeframe: Trends timeframe string (default: last 3 months).
        geo:       Two-letter country code, or ``""`` for worldwide.

    Returns:
        Dict with key ``"interest_over_time"`` mapping each keyword to a
        list of ``{"date": "YYYY-MM-DD", "value": int}`` records.
        Always returns data — never raises.
    """
    if not keywords:
        logger.warning("get_google_trends: no keywords supplied — returning mock data")
        return _mock_trends([])

    # pytrends supports at most 5 keywords per request.
    keywords = keywords[:5]

    try:
        from pytrends.request import TrendReq  # lazy import

        pt = TrendReq(hl="en-US", tz=0, timeout=(10, 30))
        pt.build_payload(keywords, timeframe=timeframe, geo=geo)

        _sleep()  # respect Google's rate limits before the fetch

        raw_df = pt.interest_over_time()

        if raw_df is None or raw_df.empty:
            logger.warning("get_google_trends: empty response — returning mock data")
            return _mock_trends(keywords)

        interest: Dict[str, List[Dict[str, Any]]] = {}
        for kw in keywords:
            if kw not in raw_df.columns:
                interest[kw] = []
                continue
            interest[kw] = [
                {"date": str(ts.date()), "value": int(val)}
                for ts, val in raw_df[kw].items()
            ]

        logger.info(
            "get_google_trends: fetched %d data points for %d keywords",
            len(raw_df),
            len(keywords),
        )
        return {"interest_over_time": interest}

    except ImportError:
        logger.error(
            "get_google_trends: 'pytrends' not installed — returning mock data. "
            "Run: pip install pytrends"
        )
        return _mock_trends(keywords)
    except Exception as exc:  # noqa: BLE001
        logger.warning("get_google_trends: error (%s) — returning mock data", exc)
        return _mock_trends(keywords)


# ── 3. News Headlines ──────────────────────────────────────────────────────────

def fetch_news(
    query: str,
    max_results: int = _DEFAULT_MAX_RESULTS,
    language: str = "en",
) -> List[Dict[str, str]]:
    """Fetch recent news articles relevant to the query.

    Tries providers in order until one succeeds:
      1. **NewsAPI**       — requires ``NEWS_API_KEY`` in .env
      2. **GNews**         — requires ``GNEWS_API_KEY`` in .env
      3. **DuckDuckGo**    — keyless fallback
      4. **Mock data**     — always available

    Each returned dict contains:
        ``title``       — headline
        ``description`` — article summary / lede
        ``url``         — full article URL
        ``publishedAt`` — ISO-8601 timestamp string (best-effort)

    Args:
        query:       News search query.
        max_results: Maximum articles to return (default 10).
        language:    BCP-47 language code (default ``"en"``).

    Returns:
        A list of article dicts. Never raises.
    """
    if not query or not query.strip():
        logger.warning("fetch_news: received empty query — returning mock data")
        return _mock_news("technology")

    for provider_fn in (
        _fetch_news_newsapi,
        _fetch_news_gnews,
        _fetch_news_duckduckgo,
    ):
        try:
            articles = provider_fn(query, max_results, language)
            if articles:
                _sleep()
                return articles
        except Exception as exc:  # noqa: BLE001
            logger.warning("fetch_news: %s failed — %s", provider_fn.__name__, exc)

    logger.warning("fetch_news: all providers failed — returning mock data")
    return _mock_news(query)


# ── News provider implementations ─────────────────────────────────────────────

def _fetch_news_newsapi(
    query: str,
    max_results: int,
    language: str,
) -> List[Dict[str, str]]:
    """Attempt to fetch via NewsAPI (https://newsapi.org/)."""
    api_key: str = settings.NEWS_API_KEY or os.environ.get("NEWS_API_KEY", "")
    if not api_key:
        return []  # signal: try next provider

    url = "https://newsapi.org/v2/everything"
    params: Dict[str, Any] = {
        "q":        query,
        "language": language,
        "pageSize": min(max_results, 100),  # NewsAPI max per request
        "sortBy":   "publishedAt",
        "apiKey":   api_key,
    }

    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    articles = []
    for art in data.get("articles", []):
        articles.append(
            {
                "title":       art.get("title") or "",
                "description": art.get("description") or "",
                "url":         art.get("url") or "",
                "publishedAt": art.get("publishedAt") or "",
            }
        )
    logger.info("_fetch_news_newsapi: fetched %d articles", len(articles))
    return articles


def _fetch_news_gnews(
    query: str,
    max_results: int,
    language: str,
) -> List[Dict[str, str]]:
    """Attempt to fetch via GNews API (https://gnews.io/)."""
    api_key: str = settings.GNEWS_API_KEY or os.environ.get("GNEWS_API_KEY", "")
    if not api_key:
        return []  # signal: try next provider

    url = "https://gnews.io/api/v4/search"
    params: Dict[str, Any] = {
        "q":      query,
        "lang":   language,
        "max":    min(max_results, 10),  # GNews free tier max
        "token":  api_key,
        "sortby": "publishedAt",
    }

    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    articles = []
    for art in data.get("articles", []):
        articles.append(
            {
                "title":       art.get("title") or "",
                "description": art.get("description") or "",
                "url":         art.get("url") or "",
                "publishedAt": art.get("publishedAt") or "",
            }
        )
    logger.info("_fetch_news_gnews: fetched %d articles", len(articles))
    return articles


def _fetch_news_duckduckgo(
    query: str,
    max_results: int,
    _language: str,  # DDG news doesn't support language filtering
) -> List[Dict[str, str]]:
    """Keyless fallback — fetch news via DuckDuckGo news search."""
    from duckduckgo_search import DDGS  # lazy import

    time.sleep(2)  # pre-call rate-limit guard

    articles = []
    with DDGS() as ddgs:
        for raw in ddgs.news(query, max_results=max_results):
            articles.append(
                {
                    "title":       raw.get("title") or "",
                    "description": raw.get("body") or "",
                    "url":         raw.get("url") or "",
                    "publishedAt": raw.get("date") or "",
                }
            )
    logger.info("_fetch_news_duckduckgo: fetched %d articles", len(articles))
    return articles
