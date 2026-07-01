"""Central settings, loaded from the .env file.

Everything secret (tokens, ids) lives in .env and is read here once.
Nothing else in the code should read environment variables directly.
"""

import logging
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Project root = two levels up from this file (src/geekspic/config.py -> repo root).
ROOT_DIR = Path(__file__).resolve().parents[2]

# Load .env from the project root into the process environment.
load_dotenv(ROOT_DIR / ".env")


# A "frozen" dataclass is a small read-only object that bundles related values.
@dataclass(frozen=True)
class Settings:
    """All configuration the pipeline needs, in one place."""

    telegram_bot_token: str
    telegram_chat_id: str
    database_path: Path


def _require(name: str) -> str:
    """Return an env var, or raise a clear error if it's missing."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing required setting '{name}'. "
            f"Copy .env.example to .env and fill it in."
        )
    return value


def load_settings() -> Settings:
    """Read settings from the environment and return a Settings object."""
    db_path = os.getenv("DATABASE_PATH", "data/geekspic.db")
    return Settings(
        telegram_bot_token=_require("TELEGRAM_BOT_TOKEN"),
        telegram_chat_id=_require("TELEGRAM_CHAT_ID"),
        # Resolve relative paths against the project root so runs work from anywhere.
        database_path=(ROOT_DIR / db_path).resolve(),
    )


def configure_logging() -> None:
    """Set up simple, readable logging for the whole pipeline."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-7s  %(name)s  %(message)s",
        datefmt="%H:%M:%S",
    )
