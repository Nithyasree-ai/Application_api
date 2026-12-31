"""CLI script to initialize or reset the local synthetic SQLite working database.

Usage:
    python -m backend.scripts.seed          # Seed only if working store is empty
    python -m backend.scripts.seed --reset  # Reset working store back to 24 original records
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.config import get_settings  # noqa: E402
from backend.app.database import seed_database  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Seed data/working/applications.db from untouched data/original/mock-input.json."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear working table and re-seed exactly the 24 original synthetic records.",
    )
    args = parser.parse_args()

    settings = get_settings()
    count = seed_database(
        settings.working_db_path,
        settings.original_data_path,
        reset=args.reset,
    )
    action = "Reset and seeded" if args.reset else "Seeded (idempotent)"
    print(
        f"{action}: {count} synthetic records in {settings.working_db_path} "
        f"(source: {settings.original_data_path})."
    )


if __name__ == "__main__":
    main()
