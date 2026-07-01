"""SQLite dedup layer: remember which items we've already seen.

This is what makes runs idempotent. The first run records every item it
alerts on; a second run immediately after finds them all "seen" and alerts
on nothing.
"""

import logging
import sqlite3
from pathlib import Path

from .sources import NewsItem

logger = logging.getLogger(__name__)


class SeenStore:
    """Tracks seen news items in a small SQLite table."""

    def __init__(self, database_path: Path):
        # Make sure the data/ folder exists before SQLite opens the file.
        database_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(database_path)
        self._create_table()

    def _create_table(self) -> None:
        """Create the seen_items table if it doesn't exist yet."""
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS seen_items (
                item_id    TEXT PRIMARY KEY,
                source     TEXT NOT NULL,
                title      TEXT NOT NULL,
                link       TEXT NOT NULL,
                seen_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.connection.commit()

    def is_seen(self, item: NewsItem) -> bool:
        """Return True if we've already recorded this item."""
        cursor = self.connection.execute(
            "SELECT 1 FROM seen_items WHERE item_id = ?",
            (item.item_id,),
        )
        return cursor.fetchone() is not None

    def mark_seen(self, item: NewsItem) -> None:
        """Record an item so future runs skip it."""
        # INSERT OR IGNORE: if the id already exists, do nothing instead of erroring.
        self.connection.execute(
            """
            INSERT OR IGNORE INTO seen_items (item_id, source, title, link)
            VALUES (?, ?, ?, ?)
            """,
            (item.item_id, item.source, item.title, item.link),
        )
        self.connection.commit()

    def filter_new(self, items: list[NewsItem]) -> list[NewsItem]:
        """Return only the items we haven't seen before."""
        return [item for item in items if not self.is_seen(item)]

    def close(self) -> None:
        """Close the database connection."""
        self.connection.close()

    # These two methods let SeenStore be used in a `with` block (a context
    # manager), which guarantees the connection is closed even if an error
    # happens partway through.
    def __enter__(self) -> "SeenStore":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
