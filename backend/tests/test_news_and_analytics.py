"""Offline tests for Daily Newspaper RSS reader, lightweight ML analytics, and API routes.

Zero network calls; RSS XML is provided inline via a fake fetcher.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.analytics_ml import ReadingPoint, analyze_readings
from app.daily_news import DailyNewsCache, NewsFeed, extract_vocabulary, parse_rss_xml
from conftest import register

NOW = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)


def _rss(items: list[tuple[str, str, str, datetime]]) -> bytes:
    parts = [
        f"""
        <item>
          <title>{title}</title>
          <link>{link}</link>
          <description><![CDATA[<p>{desc}</p>]]></description>
          <pubDate>{pub.strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate>
        </item>
        """
        for title, link, desc, pub in items
    ]
    return f"<rss version='2.0'><channel>{''.join(parts)}</channel></rss>".encode("utf-8")


def test_parse_rss_keeps_only_today_and_yesterday_and_extracts_vocab():
    feed = NewsFeed("Demo Paper", "Science", "https://example.com/rss")
    xml = _rss([
        ("Breakthrough in renewable solar desalination", "https://example.com/today",
         "Engineers demonstrated an extraordinary breakthrough reducing energy consumption.", NOW - timedelta(hours=2)),
        ("Yesterday telescope observation", "https://example.com/yesterday",
         "Astronomers captured atmospheric signatures around distant exoplanets.", NOW - timedelta(hours=30)),
        ("Old story from last week", "https://example.com/old",
         "This article must be excluded.", NOW - timedelta(days=5)),
    ])
    items = parse_rss_xml(xml, feed=feed, now=NOW)
    assert [i.url for i in items] == ["https://example.com/today", "https://example.com/yesterday"]
    assert items[0].day_label == "Today"
    assert items[1].day_label == "Yesterday"
    assert "desalination" in items[0].vocabulary or "extraordinary" in items[0].vocabulary
    assert extract_vocabulary("the and renewable desalination solar") == ["desalination", "renewable"]


def test_news_cache_deduplicates_and_tolerates_feed_failure():
    f1 = NewsFeed("A", "India", "https://a.example/rss")
    f2 = NewsFeed("B", "World", "https://b.example/rss")
    calls = []

    def fake_fetch(url: str) -> bytes:
        calls.append(url)
        if "b.example" in url:
            raise RuntimeError("timeout")
        return _rss([("Solar microgrid expansion", "https://a.example/1", "New solar microgrid launches.", NOW)])

    cache = DailyNewsCache(feeds=(f1, f2), clock=lambda: 100.0, now_fn=lambda: NOW)
    first = cache.get(http_get=fake_fetch)
    second = cache.get(http_get=fake_fetch)
    assert first["failed_feeds"] == 1
    assert len(first["items"]) == 1
    assert first["sections"] == ["India"]
    assert len(calls) == 2  # cached on second call
    assert second["items"] == first["items"]


def test_analytics_ml_trend_ema_and_outlier_filtering():
    points = [
        ReadingPoint("1", "P1", "en", "2026-12-20T10:00:00Z", 180.0, 60000, 180, 0.80, 144.0),
        ReadingPoint("2", "P2", "en", "2026-12-21T10:00:00Z", 195.0, 55000, 180, 0.85, 165.8),
        ReadingPoint("3", "P3", "en", "2026-12-22T10:00:00Z", 210.0, 51000, 180, 0.90, 189.0),
        ReadingPoint("4", "P4", "en", "2026-12-23T10:00:00Z", 2284.0, 4000, 150, 0.25, 571.0),
    ]
    res = analyze_readings(points)
    assert res["total_sessions"] == 4
    assert res["outliers_flagged"] == 1
    assert res["trend_slope_wpm"] == 15.0
    assert res["predicted_next_wpm"] == 225.0
    assert res["series"][3]["is_outlier"] is True
    assert "recommendation" in res and res["recommendation"]


def test_news_and_analytics_routes(client, app):
    app.state.news_http_get = lambda url: _rss([
        ("Morning science update", "https://example.org/s1", "Researchers published findings on superconductivity.", NOW),
    ])
    app.state.news_cache = DailyNewsCache(
        feeds=(NewsFeed("Test Feed", "Science", "https://example.org/rss"),),
        clock=lambda: 10.0,
        now_fn=lambda: NOW,
    )
    news = client.get("/api/news/daily")
    assert news.status_code == 200
    assert len(news.json()["items"]) == 1

    assert client.get("/api/analytics/insights").status_code == 401
    register(client)
    empty = client.get("/api/analytics/insights")
    assert empty.status_code == 200
    assert empty.json()["total_sessions"] == 0
