"""Entry point: run the GeeksPic pipeline a single time.

Usage:
    python scripts/run_once.py          # fetch feeds and alert on new items
    python scripts/run_once.py --seed   # mark current backlog as seen, no alerts
"""

import argparse
import sys
from pathlib import Path

# Make `src/` importable when running this script directly (not installed).
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geekspic.config import configure_logging  # noqa: E402
from geekspic.pipeline import run_once, seed_seen  # noqa: E402


def main() -> None:
    # argparse reads command-line flags like --seed.
    parser = argparse.ArgumentParser(description="Run the GeeksPic news pipeline.")
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Mark all current feed items as seen without sending alerts "
        "(one-time catch-up on a fresh database).",
    )
    args = parser.parse_args()

    configure_logging()

    if args.seed:
        seed_seen()
    else:
        run_once()


if __name__ == "__main__":
    main()
