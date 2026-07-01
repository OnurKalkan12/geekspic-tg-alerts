"""Orchestration: fetch -> find new -> alert -> mark seen.

This is the only module that wires the others together. The individual
modules (sources, store, alerts) don't know about each other.
"""

import logging
import time

import httpx

from .alerts import send_item
from .config import Settings, load_settings
from .sources import fetch_all
from .store import SeenStore

logger = logging.getLogger(__name__)

# Telegram allows roughly one message per second to a given chat. We pause
# this long between sends to stay under that limit and avoid rate-limiting.
_SECONDS_BETWEEN_SENDS = 1.2


def run_once(settings: Settings | None = None) -> int:
    """Run the pipeline a single time. Returns how many alerts were sent."""
    settings = settings or load_settings()

    items = fetch_all()

    sent_count = 0
    # `with` ensures the database and HTTP client are closed cleanly afterward.
    with SeenStore(settings.database_path) as store, httpx.Client() as client:
        new_items = store.filter_new(items)
        logger.info("%d new items to alert on", len(new_items))

        for index, item in enumerate(new_items):
            if send_item(client, settings, item):
                # Only mark as seen once the alert actually went out, so a
                # failed send is retried on the next run instead of lost.
                store.mark_seen(item)
                sent_count += 1

            # Pause between sends to respect Telegram's rate limit, but not
            # after the last item (no point waiting when we're done).
            if index < len(new_items) - 1:
                time.sleep(_SECONDS_BETWEEN_SENDS)

    logger.info("Done. Sent %d alerts.", sent_count)
    return sent_count


def seed_seen(settings: Settings | None = None) -> int:
    """Mark everything currently in the feeds as seen, WITHOUT alerting.

    Use this once on a fresh database to skip the existing backlog, so the
    channel only receives news published from now on. Returns how many items
    were recorded.
    """
    settings = settings or load_settings()

    items = fetch_all()

    seeded = 0
    with SeenStore(settings.database_path) as store:
        for item in store.filter_new(items):
            store.mark_seen(item)
            seeded += 1

    logger.info("Seeded %d items as seen (no alerts sent).", seeded)
    return seeded
