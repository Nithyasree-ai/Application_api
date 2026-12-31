# Validation Report — Swynex Technologies (Curriculum V2 / Task 02)

All validation runs were executed locally against **isolated temporary SQLite databases** seeded from the untouched synthetic baseline (`data/original/mock-input.json`). No real PII, secrets, credentials, or production systems were used.

## Summary

- **Test Suite:** `python -m unittest backend.tests.test_api -v`
- **Result:** **10 / 10 passed** (`exit_code=0`, runtime `0.940s`)
- **Evidence Files:**
  - [automated-tests.log](evidence/automated-tests.log) — raw `unittest` runner output
  - [api-smoke-check.json](evidence/api-smoke-check.json) — captured HTTP status codes and JSON request/response payloads for `T01`–`T10`
  - [validation-template.csv](validation-template.csv) — structured validation log using the task-required columns (`case_id`, `case_type`, `endpoint`, `input_summary`, `expected_result`, `observed_result`, `status`, `evidence_ref`)

> **Schema mapping note:** The original supplied `data/original/validation-template.csv` used columns `test_id,test_case,expected,observed,pass_fail,evidence` with 3 placeholder rows (`T01`–`T03`). The populated `validations/validation-template.csv` uses the expanded schema specified in the project requirements (`case_id,case_type,endpoint,input_summary,expected_result,observed_result,status,evidence_ref`) and covers `T01`–`T10`. The original template remains untouched in `data/original/validation-template.csv`.

## Validation Matrix

| Case ID | Type | Endpoint(s) | Expected Result | Observed Result | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| `T01` | Normal input | `POST /api/applications`, `GET /api/applications`, `GET /api/applications/{id}/status` | `201` on create, list grows `24 -> 25`, status returns `200` with `allowed_next_statuses: ["open", "closed"]` | `201` returned exact record, list `total=25`, status returned `200` with `["open", "closed"]` | **PASS** | `automated-tests.log`, `api-smoke-check.json#T01` |
| `T02` | Empty / missing input | `POST /api/applications` | `422` for `{}`, missing required fields, and whitespace-only `submitted_date`; store unchanged | `422` returned for all invalid inputs; store count unchanged (`24` in isolated test) | **PASS** | `automated-tests.log`, `api-smoke-check.json#T02` |
| `T03` | Constraint violation (enum) | `POST /api/applications` | `422` for unknown `status`, `role`, or `reviewer_role`; store unchanged | `422` enum error (`'pending', 'open' or 'closed'`, etc.); store unchanged | **PASS** | `automated-tests.log`, `api-smoke-check.json#T03` |
| `T04` | Constraint violation (duplicate ID) | `POST /api/applications` | `409 Conflict` for existing `APPLICATION-0001`; no overwrite | `409` `"Application 'APPLICATION-0001' already exists."` | **PASS** | `automated-tests.log`, `api-smoke-check.json#T04` |
| `T05` | Missing resource lookup | `GET /api/applications/APPLICATION-9999/status` | `404 Not Found` | `404` `"Application 'APPLICATION-9999' was not found."` | **PASS** | `automated-tests.log`, `api-smoke-check.json#T05` |
| `T06` | Valid update (`PATCH`) | `PATCH /api/applications/APPLICATION-0001/status` | `200` updating `status` and `reviewer_role`, persisted on follow-up `GET` | `200` with `status="open"`, `reviewer_role="viewer"`, verified on `GET` | **PASS** | `automated-tests.log`, `api-smoke-check.json#T06` |
| `T07` | Constraint violation (transition) | `PATCH /api/applications/APPLICATION-0004/status` | `409 Conflict` rejecting `closed -> pending` | `409` `"Invalid status transition from 'closed' to 'pending'. Allowed next statuses: open."` | **PASS** | `automated-tests.log`, `api-smoke-check.json#T07` |
| `T08` | Empty update payload | `PATCH /api/applications/APPLICATION-0001/status` | `422` requiring at least one field | `422` `"Provide at least one field to update: 'status' or 'reviewer_role'."` | **PASS** | `automated-tests.log`, `api-smoke-check.json#T08` |
| `T09` | Filtering & invalid enum filter | `GET /api/applications?...` | `200` filtered matches; `422` on invalid query enum | Isolated test: `200` (`total=2`: `APPLICATION-0001`, `APPLICATION-0013`). Smoke check (runs sequentially after `T06` updated `APPLICATION-0001`): `200` (`total=1`: `APPLICATION-0013`). Invalid filter: `422`. | **PASS** | `automated-tests.log`, `api-smoke-check.json#T09` |
| `T10` | Health & baseline integrity | `GET /health` | `200` with `24` baseline rows; `mock-input.json == practice-data.csv` with verbatim date labels | `200` `status="ok"`, `total_applications=24`, JSON and CSV verified identical | **PASS** | `automated-tests.log`, `api-smoke-check.json#T10` |

## Known Non-Blocking Warnings

- FastAPI `TestClient` emits a `StarletteDeprecationWarning` on Python 3.14 / Starlette 1.6.0 recommending `httpx2` instead of `httpx`. This does not affect runtime or test outcomes.

## Reproduce Validation Evidence

```powershell
python -m backend.scripts.run_validation_evidence
```
