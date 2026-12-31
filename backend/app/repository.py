"""SQLite repository layer with parameterized queries."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

from .database import connect
from .schemas import ApplicationRecord


class DuplicateApplicationError(Exception):
    """Raised when attempting to insert an existing application_id."""


class ApplicationNotFoundError(Exception):
    """Raised when an application_id is not present in the working store."""


def _row_to_record(row: sqlite3.Row) -> ApplicationRecord:
    return ApplicationRecord(
        application_id=row["application_id"],
        role=row["role"],
        status=row["status"],
        submitted_date=row["submitted_date"],
        reviewer_role=row["reviewer_role"],
    )


class ApplicationRepository:
    """Encapsulates all reads and writes against the working SQLite store."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def count(self) -> int:
        with connect(self.db_path) as conn:
            return int(conn.execute("SELECT COUNT(*) FROM applications;").fetchone()[0])

    def list_applications(
        self,
        *,
        status: Optional[str] = None,
        role: Optional[str] = None,
        reviewer_role: Optional[str] = None,
    ) -> list[ApplicationRecord]:
        clauses: list[str] = []
        params: list[str] = []

        if status is not None:
            clauses.append("status = ?")
            params.append(status)
        if role is not None:
            clauses.append("role = ?")
            params.append(role)
        if reviewer_role is not None:
            clauses.append("reviewer_role = ?")
            params.append(reviewer_role)

        sql = (
            "SELECT application_id, role, status, submitted_date, reviewer_role "
            "FROM applications"
        )
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY application_id ASC;"

        with connect(self.db_path) as conn:
            rows = conn.execute(sql, params).fetchall()
        return [_row_to_record(row) for row in rows]

    def get_by_id(self, application_id: str) -> Optional[ApplicationRecord]:
        with connect(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT application_id, role, status, submitted_date, reviewer_role
                FROM applications
                WHERE application_id = ?;
                """,
                (application_id,),
            ).fetchone()
        return _row_to_record(row) if row is not None else None

    def create(self, record: ApplicationRecord) -> ApplicationRecord:
        try:
            with connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO applications (
                        application_id, role, status, submitted_date, reviewer_role
                    ) VALUES (?, ?, ?, ?, ?);
                    """,
                    (
                        record.application_id,
                        record.role,
                        record.status,
                        record.submitted_date,
                        record.reviewer_role,
                    ),
                )
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise DuplicateApplicationError(
                f"Application '{record.application_id}' already exists."
            ) from exc
        return record

    def update_status(
        self,
        application_id: str,
        *,
        status: str,
        reviewer_role: str,
    ) -> ApplicationRecord:
        with connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                UPDATE applications
                SET status = ?, reviewer_role = ?
                WHERE application_id = ?;
                """,
                (status, reviewer_role, application_id),
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise ApplicationNotFoundError(
                    f"Application '{application_id}' was not found."
                )
        updated = self.get_by_id(application_id)
        if updated is None:
            raise ApplicationNotFoundError(f"Application '{application_id}' was not found.")
        return updated
