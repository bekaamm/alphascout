"""Source collectors: RSS feeds + curated indexes for crypto opportunities.

Designed to be extensible — new sources just register a callable that returns
a list of `RawItem`s.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Callable, Iterable

import feedparser
import httpx

log = logging.getLogger("alphascout.sources")


@dataclass
class RawItem:
    """A raw, unverified item discovered from some source."""
    title: str
    url: str
    source: str
    summary: str = ""
    published: str = ""
    extra: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# RSS feeds — broad crypto / airdrop coverage
# ---------------------------------------------------------------------------

DEFAULT_RSS_FEEDS: dict[str, str] = {
    # Airdrop trackers
    "airdropalert": "https://airdropalert.com/feed",
    "airdrops_io": "https://airdrops.io/feed/",
    # General crypto news with airdrop coverage
    "cointelegraph_airdrop": "https://cointelegraph.com/rss/tag/airdrops",
    "decrypt": "https://decrypt.co/feed",
    # Grant / ecosystem
    "gitcoin_blog": "https://gitcoin.co/blog/feed",
    # Mirror crypto-focused publications (curated examples; replace at will)
    "paragraph_alpha_letter": "https://paragraph.com/@alpha-letter/rss",
}


def fetch_rss(name: str, url: str, timeout: float = 10.0) -> list[RawItem]:
    """Fetch one RSS feed. Returns [] on failure (errors logged)."""
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True,
                          headers={"User-Agent": "AlphaScout/0.1"}) as client:
            r = client.get(url)
            r.raise_for_status()
            feed = feedparser.parse(r.content)
    except Exception as e:
        log.warning("rss[%s] fetch failed: %s", name, e)
        return []

    items: list[RawItem] = []
    for entry in feed.entries[:30]:
        items.append(RawItem(
            title=entry.get("title", "").strip(),
            url=entry.get("link", "").strip(),
            source=f"rss:{name}",
            summary=(entry.get("summary", "") or "").strip()[:1000],
            published=entry.get("published", entry.get("updated", "")),
            extra={"author": entry.get("author", "")},
        ))
    log.info("rss[%s]: %d items", name, len(items))
    return items


def fetch_all_rss(feeds: dict[str, str] | None = None) -> list[RawItem]:
    feeds = feeds or DEFAULT_RSS_FEEDS
    items: list[RawItem] = []
    for name, url in feeds.items():
        items.extend(fetch_rss(name, url))
    return items


# ---------------------------------------------------------------------------
# Source registry — each callable yields RawItems independently
# ---------------------------------------------------------------------------

SourceFn = Callable[[], list[RawItem]]


def all_default_sources() -> list[tuple[str, SourceFn]]:
    """Return (name, callable) pairs for all default sources."""
    return [
        ("rss", fetch_all_rss),
    ]


def collect(only: Iterable[str] | None = None) -> list[RawItem]:
    """Run all sources (or only the named subset). Returns deduped items by URL."""
    seen: set[str] = set()
    out: list[RawItem] = []
    only_set = set(only) if only else None
    for name, fn in all_default_sources():
        if only_set and name not in only_set:
            continue
        try:
            for it in fn():
                if not it.url or it.url in seen:
                    continue
                seen.add(it.url)
                out.append(it)
        except Exception as e:
            log.exception("source[%s] failed: %s", name, e)
    log.info("collected %d unique items across sources", len(out))
    return out
