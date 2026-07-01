"""Telegram alerting: send news items to a channel via the Bot API.

Uses the plain HTTP Bot API (no extra Telegram library needed) through httpx.
"""

import html
import logging
import time

import httpx

from .config import Settings
from .sources import NewsItem

logger = logging.getLogger(__name__)

# Telegram Bot API base. The {token} is filled in per request.
_API_URL = "https://api.telegram.org/bot{token}/sendMessage"

# If Telegram rate-limits us (HTTP 429), it tells us how long to wait.
# We honor that, but only retry a item this many times before giving up.
_MAX_RETRIES = 3


def _format_message(item: NewsItem) -> str:
    """Build the HTML message body for a single news item."""
    # html.escape protects against titles that contain < > & breaking the markup.
    title = html.escape(item.title)
    source = html.escape(item.source)
    return f"<b>{source}</b>\n{title}\n{item.link}"


def send_item(client: httpx.Client, settings: Settings, item: NewsItem) -> bool:
    """Send one news item to Telegram. Returns True on success, False on failure.

    If Telegram rate-limits us (HTTP 429), wait the time it asks for and retry,
    up to _MAX_RETRIES times.
    """
    url = _API_URL.format(token=settings.telegram_bot_token)
    payload = {
        "chat_id": settings.telegram_chat_id,
        "text": _format_message(item),
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }

    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            response = client.post(url, json=payload, timeout=15.0)
        except httpx.HTTPError as exc:
            # Network-level failure (timeout, DNS, connection refused).
            logger.warning("Failed to send '%s': %s", item.title, exc)
            return False

        if response.status_code == 200:
            logger.info("Sent: [%s] %s", item.source, item.title)
            return True

        # 429 = rate limited. Telegram tells us how many seconds to wait;
        # honor it and try again rather than dropping the item.
        if response.status_code == 429:
            wait = _retry_after(response)
            logger.info(
                "Rate limited (attempt %d/%d); waiting %ds before retry.",
                attempt,
                _MAX_RETRIES,
                wait,
            )
            time.sleep(wait)
            continue

        # Any other error: surface Telegram's real reason and give up on this item.
        logger.warning(
            "Telegram rejected '%s' (HTTP %s): %s",
            item.title,
            response.status_code,
            _telegram_error(response),
        )
        return False

    logger.warning("Gave up on '%s' after %d attempts.", item.title, _MAX_RETRIES)
    return False


def _retry_after(response: httpx.Response) -> int:
    """How many seconds Telegram wants us to wait, from a 429 response."""
    try:
        # Telegram nests this as parameters.retry_after in the JSON body.
        seconds = response.json()["parameters"]["retry_after"]
        return int(seconds) + 1  # +1 second of margin
    except (ValueError, KeyError, TypeError):
        return 5  # sensible default if the field is missing


def _telegram_error(response: httpx.Response) -> str:
    """Pull Telegram's human-readable error description out of a response."""
    try:
        return response.json().get("description", response.text)
    except ValueError:  # body wasn't JSON
        return response.text
