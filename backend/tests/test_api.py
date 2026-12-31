"""Automated API validation tests for Swynex Technologies — Curriculum V2 / Task 02.

Works with both standard library unittest and pytest:
    python -m unittest backend.tests.test_api -v
    pytest backend/tests/test_api.py -v
"""

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.config import REPO_ROOT, Settings
from backend.app.main import create_app


class ApplicationApiValidationTests(unittest.TestCase):
    """Isolated tests run against a temporary SQLite copy so original/working stores stay clean."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "applications.test.db"
        self.original_json_path = REPO_ROOT / "data" / "original" / "mock-input.json"
        self.original_csv_path = REPO_ROOT / "data" / "original" / "practice-data.csv"

        settings = Settings(
            app_env="test",
            api_host="127.0.0.1",
            api_port=8000,
            original_data_path=self.original_json_path,
            working_db_path=self.db_path,
            cors_origins=("http://localhost:5173",),
        )
        self.app = create_app(settings_override=settings)
        self.client_cm = TestClient(self.app)
        self.client = self.client_cm.__enter__()

    def tearDown(self) -> None:
        self.client_cm.__exit__(None, None, None)
        self._tmpdir.cleanup()

    def test_T01_normal_create_list_and_status(self) -> None:
        payload = {
            "application_id": "APPLICATION-0025",
            "role": "requester",
            "status": "pending",
            "submitted_date": "Submitted Date 6",
            "reviewer_role": "recruiter",
        }
        create_res = self.client.post("/api/applications", json=payload)
        self.assertEqual(create_res.status_code, 201, create_res.text)
        self.assertEqual(create_res.json(), payload)

        list_res = self.client.get("/api/applications")
        self.assertEqual(list_res.status_code, 200, list_res.text)
        body = list_res.json()
        self.assertEqual(body["total"], 25)
        self.assertTrue(
            any(item["application_id"] == "APPLICATION-0025" for item in body["items"])
        )

        status_res = self.client.get("/api/applications/APPLICATION-0025/status")
        self.assertEqual(status_res.status_code, 200, status_res.text)
        status_body = status_res.json()
        self.assertEqual(status_body["application_id"], "APPLICATION-0025")
        self.assertEqual(status_body["status"], "pending")
        self.assertEqual(status_body["submitted_date"], "Submitted Date 6")
        self.assertEqual(status_body["allowed_next_statuses"], ["open", "closed"])

    def test_T02_empty_and_missing_required_fields_rejected(self) -> None:
        empty_res = self.client.post("/api/applications", json={})
        self.assertEqual(empty_res.status_code, 422, empty_res.text)

        missing_role_status = self.client.post(
            "/api/applications",
            json={
                "application_id": "APPLICATION-0026",
                "submitted_date": "Submitted Date 6",
                "reviewer_role": "recruiter",
            },
        )
        self.assertEqual(missing_role_status.status_code, 422, missing_role_status.text)

        blank_date = self.client.post(
            "/api/applications",
            json={
                "application_id": "APPLICATION-0027",
                "role": "owner",
                "status": "pending",
                "submitted_date": "   ",
                "reviewer_role": "viewer",
            },
        )
        self.assertEqual(blank_date.status_code, 422, blank_date.text)

        # Store must remain untouched at 24 baseline records.
        list_res = self.client.get("/api/applications")
        self.assertEqual(list_res.json()["total"], 24)

    def test_T03_invalid_enum_constraint_violation_rejected(self) -> None:
        invalid_status = self.client.post(
            "/api/applications",
            json={
                "application_id": "APPLICATION-0028",
                "role": "owner",
                "status": "archived",
                "submitted_date": "Submitted Date 6",
                "reviewer_role": "recruiter",
            },
        )
        self.assertEqual(invalid_status.status_code, 422, invalid_status.text)

        invalid_reviewer = self.client.post(
            "/api/applications",
            json={
                "application_id": "APPLICATION-0029",
                "role": "owner",
                "status": "open",
                "submitted_date": "Submitted Date 6",
                "reviewer_role": "hiring_manager",
            },
        )
        self.assertEqual(invalid_reviewer.status_code, 422, invalid_reviewer.text)

        invalid_role = self.client.post(
            "/api/applications",
            json={
                "application_id": "APPLICATION-0030",
                "role": "admin",
                "status": "open",
                "submitted_date": "Submitted Date 6",
                "reviewer_role": "viewer",
            },
        )
        self.assertEqual(invalid_role.status_code, 422, invalid_role.text)

        self.assertEqual(self.client.get("/api/applications").json()["total"], 24)

    def test_T04_duplicate_application_id_rejected(self) -> None:
        duplicate_res = self.client.post(
            "/api/applications",
            json={
                "application_id": "APPLICATION-0001",
                "role": "owner",
                "status": "pending",
                "submitted_date": "Submitted Date 1",
                "reviewer_role": "recruiter",
            },
        )
        self.assertEqual(duplicate_res.status_code, 409, duplicate_res.text)
        self.assertIn("already exists", duplicate_res.json()["detail"])
        self.assertEqual(self.client.get("/api/applications").json()["total"], 24)

    def test_T05_missing_application_status_returns_404(self) -> None:
        res = self.client.get("/api/applications/APPLICATION-9999/status")
        self.assertEqual(res.status_code, 404, res.text)
        self.assertIn("not found", res.json()["detail"])

    def test_T06_valid_status_patch_persists(self) -> None:
        patch_res = self.client.patch(
            "/api/applications/APPLICATION-0001/status",
            json={"status": "open", "reviewer_role": "viewer"},
        )
        self.assertEqual(patch_res.status_code, 200, patch_res.text)
        body = patch_res.json()
        self.assertEqual(body["status"], "open")
        self.assertEqual(body["reviewer_role"], "viewer")
        self.assertEqual(body["submitted_date"], "Submitted Date 1")

        verify_res = self.client.get("/api/applications/APPLICATION-0001/status")
        self.assertEqual(verify_res.status_code, 200)
        self.assertEqual(verify_res.json()["status"], "open")
        self.assertEqual(verify_res.json()["reviewer_role"], "viewer")

    def test_T07_invalid_status_transition_rejected(self) -> None:
        # APPLICATION-0004 starts in 'closed'; closed -> pending is disallowed.
        before = self.client.get("/api/applications/APPLICATION-0004/status").json()
        self.assertEqual(before["status"], "closed")

        res = self.client.patch(
            "/api/applications/APPLICATION-0004/status",
            json={"status": "pending"},
        )
        self.assertEqual(res.status_code, 409, res.text)
        self.assertIn("Invalid status transition", res.json()["detail"])

        after = self.client.get("/api/applications/APPLICATION-0004/status").json()
        self.assertEqual(after["status"], "closed")

    def test_T08_empty_patch_body_rejected(self) -> None:
        res = self.client.patch("/api/applications/APPLICATION-0001/status", json={})
        self.assertEqual(res.status_code, 422, res.text)

    def test_T09_query_filters_and_invalid_filter_enum(self) -> None:
        res = self.client.get(
            "/api/applications",
            params={"status": "pending", "role": "owner", "reviewer_role": "recruiter"},
        )
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["total"], 2)
        ids = [item["application_id"] for item in body["items"]]
        self.assertEqual(ids, ["APPLICATION-0001", "APPLICATION-0013"])

        bad_filter = self.client.get("/api/applications", params={"status": "invalid"})
        self.assertEqual(bad_filter.status_code, 422, bad_filter.text)

    def test_T10_health_and_baseline_data_integrity(self) -> None:
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200, health.text)
        h_body = health.json()
        self.assertEqual(h_body["status"], "ok")
        self.assertEqual(h_body["total_applications"], 24)
        self.assertEqual(h_body["dataset_label"], "SYNTHETIC / PRACTICE DATA")

        original_json = json.loads(self.original_json_path.read_text(encoding="utf-8"))
        with self.original_csv_path.open("r", encoding="utf-8", newline="") as fh:
            original_csv = list(csv.DictReader(fh))
        self.assertEqual(len(original_json), 24)
        self.assertEqual(original_json, original_csv)
        self.assertEqual(original_json[0]["submitted_date"], "Submitted Date 1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
