"""Capture raw automated test output and structured API request/response evidence.

Runs strictly against isolated temporary SQLite databases so data/original/ and
data/working/applications.db remain untouched.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.config import Settings  # noqa: E402
from backend.app.main import create_app  # noqa: E402

EVIDENCE_DIR = REPO_ROOT / "validations" / "evidence"


def capture_unittest_log() -> int:
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "backend.tests.test_api", "-v"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    combined = (
        f"$ python -m unittest backend.tests.test_api -v\n"
        f"exit_code={proc.returncode}\n\n"
        f"--- STDOUT ---\n{proc.stdout}\n"
        f"--- STDERR ---\n{proc.stderr}"
    )
    (EVIDENCE_DIR / "automated-tests.log").write_text(combined, encoding="utf-8")
    return proc.returncode


def capture_api_smoke_check() -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        settings = Settings(
            app_env="validation",
            api_host="127.0.0.1",
            api_port=8000,
            original_data_path=REPO_ROOT / "data" / "original" / "mock-input.json",
            working_db_path=Path(tmpdir) / "validation.db",
            cors_origins=("http://localhost:5173",),
        )
        with TestClient(create_app(settings_override=settings)) as client:
            health = client.get("/health")
            entries.append(
                {
                    "case_id": "T10",
                    "method": "GET",
                    "path": "/health",
                    "status_code": health.status_code,
                    "response": health.json(),
                }
            )

            create_payload = {
                "application_id": "APPLICATION-0025",
                "role": "requester",
                "status": "pending",
                "submitted_date": "Submitted Date 6",
                "reviewer_role": "recruiter",
            }
            created = client.post("/api/applications", json=create_payload)
            listed = client.get("/api/applications")
            fetched_status = client.get("/api/applications/APPLICATION-0025/status")
            entries.append(
                {
                    "case_id": "T01",
                    "method": "POST / GET / GET status",
                    "path": "/api/applications",
                    "request": create_payload,
                    "post_status_code": created.status_code,
                    "post_response": created.json(),
                    "list_status_code": listed.status_code,
                    "list_total_after_create": listed.json()["total"],
                    "status_code": fetched_status.status_code,
                    "status_response": fetched_status.json(),
                }
            )

            empty_post = client.post("/api/applications", json={})
            missing_post = client.post(
                "/api/applications",
                json={
                    "application_id": "APPLICATION-0026",
                    "submitted_date": "Submitted Date 6",
                    "reviewer_role": "recruiter",
                },
            )
            entries.append(
                {
                    "case_id": "T02",
                    "method": "POST",
                    "path": "/api/applications",
                    "empty_body_status_code": empty_post.status_code,
                    "empty_body_response": empty_post.json(),
                    "missing_fields_status_code": missing_post.status_code,
                    "missing_fields_response": missing_post.json(),
                    "list_total_after_rejected": client.get("/api/applications").json()["total"],
                }
            )

            bad_enum_payload = {
                "application_id": "APPLICATION-0028",
                "role": "owner",
                "status": "archived",
                "submitted_date": "Submitted Date 6",
                "reviewer_role": "recruiter",
            }
            bad_enum = client.post("/api/applications", json=bad_enum_payload)
            entries.append(
                {
                    "case_id": "T03",
                    "method": "POST",
                    "path": "/api/applications",
                    "request": bad_enum_payload,
                    "status_code": bad_enum.status_code,
                    "response": bad_enum.json(),
                }
            )

            dup_payload = {
                "application_id": "APPLICATION-0001",
                "role": "owner",
                "status": "pending",
                "submitted_date": "Submitted Date 1",
                "reviewer_role": "recruiter",
            }
            dup = client.post("/api/applications", json=dup_payload)
            entries.append(
                {
                    "case_id": "T04",
                    "method": "POST",
                    "path": "/api/applications",
                    "request": dup_payload,
                    "status_code": dup.status_code,
                    "response": dup.json(),
                }
            )

            missing_id = client.get("/api/applications/APPLICATION-9999/status")
            entries.append(
                {
                    "case_id": "T05",
                    "method": "GET",
                    "path": "/api/applications/APPLICATION-9999/status",
                    "status_code": missing_id.status_code,
                    "response": missing_id.json(),
                }
            )

            patch_ok = client.patch(
                "/api/applications/APPLICATION-0001/status",
                json={"status": "open", "reviewer_role": "viewer"},
            )
            entries.append(
                {
                    "case_id": "T06",
                    "method": "PATCH",
                    "path": "/api/applications/APPLICATION-0001/status",
                    "request": {"status": "open", "reviewer_role": "viewer"},
                    "status_code": patch_ok.status_code,
                    "response": patch_ok.json(),
                }
            )

            patch_bad_transition = client.patch(
                "/api/applications/APPLICATION-0004/status",
                json={"status": "pending"},
            )
            entries.append(
                {
                    "case_id": "T07",
                    "method": "PATCH",
                    "path": "/api/applications/APPLICATION-0004/status",
                    "request": {"status": "pending"},
                    "status_code": patch_bad_transition.status_code,
                    "response": patch_bad_transition.json(),
                }
            )

            patch_empty = client.patch(
                "/api/applications/APPLICATION-0001/status",
                json={},
            )
            entries.append(
                {
                    "case_id": "T08",
                    "method": "PATCH",
                    "path": "/api/applications/APPLICATION-0001/status",
                    "request": {},
                    "status_code": patch_empty.status_code,
                    "response": patch_empty.json(),
                }
            )

            filtered = client.get(
                "/api/applications",
                params={"status": "pending", "role": "owner", "reviewer_role": "recruiter"},
            )
            bad_filter = client.get("/api/applications", params={"status": "invalid"})
            entries.append(
                {
                    "case_id": "T09",
                    "method": "GET",
                    "path": "/api/applications?status=pending&role=owner&reviewer_role=recruiter",
                    "status_code": filtered.status_code,
                    "response": filtered.json(),
                    "invalid_filter_status_code": bad_filter.status_code,
                    "invalid_filter_response": bad_filter.json(),
                }
            )

    (EVIDENCE_DIR / "api-smoke-check.json").write_text(
        json.dumps(entries, indent=2) + "\n",
        encoding="utf-8",
    )
    return entries


def main() -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    exit_code = capture_unittest_log()
    entries = capture_api_smoke_check()
    print(f"Saved automated-tests.log (exit_code={exit_code}) and {len(entries)} api-smoke-check.json entries.")
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
