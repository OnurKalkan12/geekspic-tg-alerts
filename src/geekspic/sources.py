"""RSS feed list and fetch logic.

Fetches each feed, parses it, and returns a flat list of news items.
If one feed is down or malformed, it logs a warning and keeps going —
one broken source must never stop the whole run.
"""

import logging
from dataclasses import dataclass

import feedparser

logger = logging.getLogger(__name__)

# The feeds we pull for step 1. (name, url)
FEEDS: list[tuple[str, str]] = [
    ("Deadline", "https://deadline.com/feed/"),
    ("Variety", "https://variety.com/feed/"),
    ("The Wrap", "https://www.thewrap.com/feed/"),
    ("ScreenRant", "https://screenrant.com/feed/"),
    ("IGN", "https://feeds.ign.com/ign/all"),
]


@dataclass(frozen=True)
class NewsItem:
    """A single entry pulled from a feed."""

    source: str  # which feed it came from, e.g. "Variety"
    item_id: str  # stable unique id used for dedup
    title: str
    link: str


def _entry_id(entry, link: str, title: str) -> str:
    """Pick the most stable unique id available for a feed entry."""
    # Most feeds provide a guid/id; fall back to the link, then the title.
    return getattr(entry, "id", None) or link or title


def fetch_feed(name: str, url: str) -> list[NewsItem]:
    """Fetch and parse a single feed. Returns [] on any failure (fail soft)."""
    try:
        parsed = feedparser.parse(url)
    except Exception as exc:  # network/parse errors should not crash the run
        logger.warning("Feed '%s' failed to fetch: %s", name, exc)
        return []

    # feedparser sets .bozo when the feed is malformed; we still try to use it.
    if parsed.bozo:
        logger.warning("Feed '%s' may be malformed: %s", name, parsed.bozo_exception)

    items: list[NewsItem] = []
    for entry in parsed.entries:
        link = getattr(entry, "link", "")
        title = getattr(entry, "title", "(no title)")
        items.append(
            NewsItem(
                source=name,
                item_id=_entry_id(entry, link, title),
                title=title,
                link=link,
            )
        )

    logger.info("Feed '%s': %d items", name, len(items))
    return items


def fetch_all(feeds: list[tuple[str, str]] | None = None) -> list[NewsItem]:
    """Fetch every feed and return all items combined."""
    feeds = feeds if feeds is not None else FEEDS
    all_items: list[NewsItem] = []
    for name, url in feeds:
        all_items.extend(fetch_feed(name, url))
    logger.info("Fetched %d items across %d feeds", len(all_items), len(feeds))
    return all_items
