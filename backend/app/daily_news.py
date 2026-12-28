"""Daily Newspaper RSS reader (today and yesterday only) with vocabulary extraction.

Reads standard public RSS feeds only (headlines, short summaries, links, publication dates) —
never scrapes or stores full copyrighted articles. Caches in memory for 15 minutes for fast loads.
Zero network calls in tests: callers inject `http_get`.
"""

from __future__ import annotations

import html
import re
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import httpx

CACHE_TTL_SECONDS = 900.0
MAX_AGE_HOURS = 48.0  # today or yesterday only
MAX_ITEMS_PER_FEED = 8
REQUEST_TIMEOUT_SECONDS = 6.0
TAG_RE = re.compile(r"<[^>]+>")
WORD_RE = re.compile(r"[A-Za-z]{7,}")

# Common long everyday words skipped when highlighting modern newspaper vocabulary.
COMMON_WORDS = frozenset(
    {
        "because", "between", "through", "against", "without", "another", "however",
        "already", "always", "around", "before", "behind", "during", "enough", "general",
        "getting", "herself", "himself", "hundred", "include", "instead", "million",
        "morning", "nothing", "outside", "percent", "picture", "perhaps", "present",
        "problem", "program", "project", "public", "quarter", "question", "quickly",
        "reading", "records", "reports", "results", "running", "several", "showing",
        "similar", "someone", "special", "started", "stories", "subject", "support",
        "talking", "through", "tonight", "towards", "weather", "weekend", "whether",
        "without", "working", "writing", "country", "company", "people", "should",
        "service", "stating", "following", "according", "national", "international",
        "government", "official", "officials", "reported", "announced", "expected",
        "saturday", "sunday", "monday", "tuesday", "wednesday", "thursday", "friday",
        "january", "february", "august", "september", "october", "november", "december",
        "edition", "reuters", "hindu", "updated", "published", "article", "section",
        "england", "britain", "america", "chinese", "russian", "indian", "minutes",
    }
)


@dataclass(frozen=True)
class NewsFeed:
    name: str
    section: str
    url: str


DEFAULT_FEEDS: tuple[NewsFeed, ...] = (
    NewsFeed("The Hindu", "India", "https://www.thehindu.com/news/national/feeder/default.rss"),
    NewsFeed("BBC News", "India", "https://feeds.bbci.co.uk/news/world/asia/india/rss.xml"),
    NewsFeed("BBC News", "World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    NewsFeed("The Hindu", "Science", "https://www.thehindu.com/sci-tech/science/feeder/default.rss"),
    NewsFeed("BBC News", "Science", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
    NewsFeed("BBC News", "Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
)


@dataclass(frozen=True)
class NewsItem:
    id: str
    title: str
    summary: str
    section: str
    source: str
    url: str
    published_at: str
    day_label: str  # "Today" | "Yesterday"
    vocabulary: list[str]
    word_count: int


def _clean_text(raw: str | None) -> str:
    if not raw:
        return ""
    text = html.unescape(TAG_RE.sub(" ", raw))
    return re.sub(r"\s+", " ", text).strip()


def extract_vocabulary(text: str, limit: int = 6) -> list[str]:
    """Pick up to `limit` distinct informative newspaper words (pure Python, zero deps)."""
    seen: set[str] = set()
    candidates: list[str] = []
    for match in WORD_RE.findall(text):
        word = match.lower()
        if word in COMMON_WORDS or word in seen:
            continue
        seen.add(word)
        candidates.append(word)
    # Prefer richer, longer words first, then stable order.
    candidates.sort(key=lambda w: (-len(w), w))
    return candidates[:limit]


def _parse_pub_date(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        dt = parsedate_to_datetime(raw.strip())
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError, IndexError):
        return None


def parse_rss_xml(
    xml_bytes: bytes,
    *,
    feed: NewsFeed,
    now: datetime,
    max_items: int = MAX_ITEMS_PER_FEED,
) -> list[NewsItem]:
    """Parse one RSS XML document and keep only items published today or yesterday (<=48h)."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return []
    cutoff = now - timedelta(hours=MAX_AGE_HOURS)
    today_date = now.date()
    items: list[NewsItem] = []

    for elem in root.findall(".//item"):
        title = _clean_text(elem.findtext("title"))
        link = (elem.findtext("link") or "").strip()
        summary = _clean_text(elem.findtext("description"))[:320]
        if not title or not link.startswith(("http://", "https://")):
            continue
        pub_dt = _parse_pub_date(elem.findtext("pubDate"))
        if pub_dt is None or pub_dt < cutoff or pub_dt > now + timedelta(hours=2):
            continue
        day_label = "Today" if pub_dt.date() >= today_date else "Yesterday"
        combined = f"{title} {summary}"
        words = combined.split()
        items.append(
            NewsItem(
                id=f"{feed.section.lower()}-{abs(hash(link)) % 10**10}",
                title=title,
                summary=summary,
                section=feed.section,
                source=feed.name,
                url=link,
                published_at=pub_dt.isoformat(),
                day_label=day_label,
                vocabulary=extract_vocabulary(combined),
                word_count=len(words),
            )
        )
        if len(items) >= max_items:
            break
    return items


class DailyNewsCache:
    """In-memory 15-minute cache for daily newspaper headlines and vocabulary."""

    def __init__(
        self,
        *,
        feeds: tuple[NewsFeed, ...] = DEFAULT_FEEDS,
        ttl_seconds: float = CACHE_TTL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        now_fn: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._feeds = feeds
        self._ttl = ttl_seconds
        self._clock = clock
        self._now = now_fn
        self._expires_at = 0.0
        self._cached: dict[str, Any] | None = None

    def get(
        self,
        *,
        section: str | None = None,
        http_get: Callable[[str], bytes] | None = None,
    ) -> dict[str, Any]:
        ts = self._clock()
        if self._cached is None or ts >= self._expires_at:
            now = self._now()
            all_items: list[NewsItem] = []
            seen_urls: set[str] = set()
            failed_feeds = 0
            fetcher = http_get or _default_fetch
            with ThreadPoolExecutor(max_workers=max(1, len(self._feeds))) as pool:
                future_map = {pool.submit(fetcher, feed.url): feed for feed in self._feeds}
                for fut in as_completed(future_map):
                    feed = future_map[fut]
                    try:
                        raw = fut.result()
                    except Exception:
                        failed_feeds += 1
                        continue
                    for item in parse_rss_xml(raw, feed=feed, now=now):
                        if item.url in seen_urls:
                            continue
                        seen_urls.add(item.url)
                        all_items.append(item)
            all_items.sort(key=lambda x: x.published_at, reverse=True)
            sections = sorted({item.section for item in all_items})
            self._cached = {
                "updated_at": now.isoformat(),
                "window_hours": int(MAX_AGE_HOURS),
                "sections": sections,
                "failed_feeds": failed_feeds,
                "items": [asdict(item) for item in all_items],
            }
            self._expires_at = ts + self._ttl

        payload = self._cached
        if section and section.lower() != "all":
            wanted = section.lower()
            filtered = [i for i in payload["items"] if i["section"].lower() == wanted]
            return {**payload, "items": filtered}
        return payload


def _default_fetch(url: str) -> bytes:
    with httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS, follow_redirects=True) as client:
        resp = client.get(url, headers={"User-Agent": "OryvaReadingApp/1.0 (+https://github.com/Santhosh-p653/oryva)"})
        resp.raise_for_status()
        return resp.content
