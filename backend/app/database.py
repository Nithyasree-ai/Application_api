"""SQLite database initialization and seeding from untouched original synthetic data."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import json
import sqlite3
from pathlib import Path

from .schemas import ApplicationRecord

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS applications (
    application_id TEXT PRIMARY KEY,
    role TEXT NOT NULL CHECK (role IN ('owner', 'agent', 'requester')),
    status TEXT NOT NULL CHECK (status IN ('pending', 'open', 'closed')),
    submitted_date TEXT NOT NULL CHECK (length(trim(submitted_date)) > 0),
    reviewer_role TEXT NOT NULL CHECK (reviewer_role IN ('recruiter', 'viewer'))
);
"""


@contextmanager
def connect(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Open a SQLite connection, manage transaction commit/rollback, and always close."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_schema(conn: sqlite3.Connection) -> None:
    """Create the applications table if it does not already exist."""
    conn.executescript(SCHEMA_SQL)
    conn.commit()


def load_original_records(original_data_path: Path) -> list[ApplicationRecord]:
    """Read and strictly validate the untouched baseline records without mutating them."""
    raw = json.loads(original_data_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"Expected a JSON array in {original_data_path}")
    return [ApplicationRecord.model_validate(item) for item in raw]


def seed_database(
    db_path: Path,
    original_data_path: Path,
    *,
    reset: bool = False,
) -> int:
    """Seed the working SQLite database from the original synthetic JSON file.

    Returns the total number of rows present in the working store after seeding.
    """
    records = load_original_records(original_data_path)
    with connect(db_path) as conn:
        init_schema(conn)
        if reset:
            conn.execute("DELETE FROM applications;")
            conn.commit()
        existing_count = conn.execute("SELECT COUNT(*) FROM applications;").fetchone()[0]
        if existing_count == 0:
            conn.executemany(
                """
                INSERT INTO applications (
                    application_id, role, status, submitted_date, reviewer_role
                ) VALUES (?, ?, ?, ?, ?);
                """,
                [
                    (
                        rec.application_id,
                        rec.role,
                        rec.status,
                        rec.submitted_date,
                        rec.reviewer_role,
                    )
                    for rec in records
                ],
            )
            conn.commit()
        return int(conn.execute("SELECT COUNT(*) FROM applications;").fetchone()[0])
