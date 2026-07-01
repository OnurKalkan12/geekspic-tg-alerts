"""Basic tests for the sources and store modules.

These run offline — they don't hit real feeds or Telegram.
"""

import sqlite3
from pathlib import Path

from geekspic.sources import NewsItem
from geekspic.store import SeenStore


def _item(item_id: str = "abc123") -> NewsItem:
    """Helper: build a sample news item."""
    return NewsItem(
        source="Variety",
        item_id=item_id,
        title="Some Movie Gets a Sequel",
        link="https://variety.com/example",
    )


def test_unseen_item_is_new(tmp_path: Path):
    """A fresh store should treat any item as not-yet-seen."""
    db = tmp_path / "test.db"
    with SeenStore(db) as store:
        assert store.is_seen(_item()) is False


def test_marking_seen_makes_it_seen(tmp_path: Path):
    """After marking an item seen, is_seen returns True."""
    db = tmp_path / "test.db"
    with SeenStore(db) as store:
        item = _item()
        store.mark_seen(item)
        assert store.is_seen(item) is True


def test_filter_new_excludes_seen_items(tmp_path: Path):
    """filter_new should drop items already recorded and keep the rest."""
    db = tmp_path / "test.db"
    with SeenStore(db) as store:
        old = _item("old")
        new = _item("new")
        store.mark_seen(old)

        result = store.filter_new([old, new])

        assert result == [new]


def test_dedup_is_idempotent(tmp_path: Path):
    """Marking the same item twice must not create duplicate rows."""
    db = tmp_path / "test.db"
    with SeenStore(db) as store:
        item = _item()
        store.mark_seen(item)
        store.mark_seen(item)  # second time should be a no-op

        count = store.connection.execute(
            "SELECT COUNT(*) FROM seen_items"
        ).fetchone()[0]
        assert count == 1
