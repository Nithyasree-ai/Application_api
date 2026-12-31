# Swynex Technologies — Application API (Curriculum V2 / Task 02)

> **SYNTHETIC / PRACTICE DATA ONLY.** This repository implements a simulated recruitment portal for Swynex Technologies Curriculum V2 / Task 02 (*"Build application API"*). All 24 baseline records and example payloads are strictly fictional. Do **not** commit passwords, API keys, real PII, or production/external account references.

---

## 1. Repository Overview

```text
.
├── .env.example                      # Local config template (no secrets)
├── .gitignore                        # Ignores .env, caches, venv, node_modules, dist
├── README.md                         # Project overview, workflow, setup & reproduction
├── data/
│   ├── original/                     # Untouched supplied input files
│   │   ├── mock-input.json           # Baseline 24 synthetic application records
│   │   ├── practice-data.csv         # Supplied CSV (verified identical to mock-input.json)
│   │   ├── data-dictionary.csv       # Original supplied data dictionary
│   │   └── validation-template.csv   # Original supplied 3-row validation template
│   ├── working/
│   │   └── applications.db           # Working SQLite store seeded from data/original/
│   └── data-dictionary.csv           # Reconstructed/enriched dictionary with enums & rules
├── backend/
│   ├── app/
│   │   ├── config.py                 # Env-driven settings with safe local defaults
│   │   ├── database.py               # SQLite schema, connection context manager, seeding
│   │   ├── repository.py             # Parameterized SQLite CRUD queries
│   │   ├── schemas.py                # Strict Pydantic v2 models, enums & transition rules
│   │   └── main.py                   # FastAPI routes, CORS, OpenAPI metadata, /health
│   ├── scripts/
│   │   ├── seed.py                   # Idempotent seed / --reset CLI for working SQLite DB
│   │   └── run_validation_evidence.py# Runs unittest & captures raw HTTP evidence
│   ├── tests/
│   │   └── test_api.py               # 10 automated API tests (unittest & pytest-compatible)
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts                # Dev proxy: /api & /health -> http://127.0.0.1:8000
│   └── src/
│       ├── main.tsx
│       ├── App.tsx                   # Synthetic Recruitment Portal UI
│       ├── api.ts                    # Typed fetch client
│       ├── types.ts                  # Exact 5-field TypeScript types & enum constants
│       └── styles.css
└── validations/
    ├── validation-template.csv       # Populated validation matrix (T01–T10)
    ├── VALIDATION_REPORT.md          # Detailed expected vs observed report
    └── evidence/
        ├── automated-tests.log       # Raw automated test runner output
        └── api-smoke-check.json      # Captured HTTP status codes & JSON payloads
```

---

## 2. Tools & Stack Choices

| Layer | Choice | Why |
| --- | --- | --- |
| **Backend API** | Python 3.14 + FastAPI + Pydantic v2 + Uvicorn | Strict request/response validation (`extra="forbid"`), automatic OpenAPI/Swagger (`/docs`), minimal boilerplate. |
| **Working Store** | SQLite (`data/working/applications.db`) | Zero-dependency, reproducible local database enforcing primary key uniqueness and `CHECK` enum constraints at the storage layer too. |
| **Frontend UI** | React 19 + Vite + TypeScript | Lightweight local recruitment portal with strict typing, instant filtering, create form, status inspector/updater, and persistent **SYNTHETIC / PRACTICE DATA** banner. |
| **Validation / Tests** | `unittest` (also `pytest`-compatible) + FastAPI `TestClient` | Runs out of the box with isolated temporary SQLite databases so original and working datasets are never polluted. |

---

## 3. Original-to-Working Workflow & Schema Changes

1. **Preserve Originals (`data/original/`)**
   - `mock-input.json` (24 records), `practice-data.csv` (24 records), original `data-dictionary.csv`, and original `validation-template.csv` are copied verbatim into `data/original/` and **never modified**.
   - **Important note on `practice-data.csv`:** Although an earlier task prompt noted that `practice-data.csv` might not be supplied separately, **`practice-data.csv` was present in the workspace** alongside `mock-input.json`. Both files were programmatically compared and confirmed **record-for-record identical** (24 rows, exact same 5 fields and values; verified by automated test `T10`). `mock-input.json` is configured as the default seed source (`ORIGINAL_DATA_PATH=data/original/mock-input.json`).

2. **Reconstruct Documentation (`data/data-dictionary.csv`)**
   - Preserved the original 3-column CSV at `data/original/data-dictionary.csv`.
   - Created an expanded `data/data-dictionary.csv` documenting data types, required flags, observed enums, constraints, and units/formats:
     - `application_id` — required unique string (`APPLICATION-0001`..`APPLICATION-0024` baseline; API pattern `^[A-Za-z0-9][A-Za-z0-9_-]{1,63}$`)
     - `role` — enum: `owner`, `agent`, `requester`
     - `status` — enum: `pending`, `open`, `closed`
     - `submitted_date` — required non-empty string preserved **verbatim** (not coerced)
     - `reviewer_role` — enum: `recruiter`, `viewer`

3. **Seed Working Store (`data/working/applications.db`)**
   - `python -m backend.scripts.seed` validates the 24 original records and inserts them into SQLite only when the table is empty (`--reset` clears and re-seeds the 24 baseline records).
   - Core record schema keeps the exact 5 field names with no added/coerced fields: `application_id`, `role`, `status`, `submitted_date`, `reviewer_role`.

4. **Reconstruct Validation Log (`validations/validation-template.csv`)**
   - Preserved the original 3-row template (`test_id,test_case,expected,observed,pass_fail,evidence`) at `data/original/validation-template.csv`.
   - Populated `validations/validation-template.csv` with the expanded required columns (`case_id,case_type,endpoint,input_summary,expected_result,observed_result,status,evidence_ref`) covering `T01`–`T10`, backed by raw evidence files in `validations/evidence/`.

---

## 4. API Reference

Interactive Swagger UI is available at `http://127.0.0.1:8000/docs` (ReDoc at `/redoc`, schema at `/openapi.json`).

| Method | Path | Purpose | Status Codes |
| --- | --- | --- | --- |
| `GET` | `/health` | Service status, dataset label, total working record count | `200` |
| `POST` | `/api/applications` | Create a new synthetic application record (exact 5 fields) | `201`, `409` (duplicate ID), `422` (missing/invalid) |
| `GET` | `/api/applications` | List records with optional enum query filters (`status`, `role`, `reviewer_role`) | `200`, `422` (invalid enum filter) |
| `GET` | `/api/applications/{application_id}/status` | Fetch status, exact record metadata, and `allowed_next_statuses` | `200`, `404` (not found) |
| `PATCH` | `/api/applications/{application_id}/status` | Update `status` and/or `reviewer_role` with transition validation | `200`, `404`, `409` (invalid transition), `422` (empty/invalid) |

### Allowed Status Transitions (`PATCH`)

- `pending` → `open`, `closed`
- `open` → `pending`, `closed`
- `closed` → `open` *(note: `closed` → `pending` is rejected with `409 Conflict`)*
- Keeping the same `status` while updating `reviewer_role` is allowed.

---

## 5. Assumptions & Limitations

- **`submitted_date` format discrepancy:** The original `data-dictionary.csv` lists `ISO date/time` as the unit/meaning for `submitted_date`, whereas both `mock-input.json` and `practice-data.csv` contain placeholder labels (`"Submitted Date 1"` through `"Submitted Date 5"`). Per data-integrity rules, values are **preserved verbatim** as non-empty strings without coercing them into fabricated dates. Whitespace-only or missing values are rejected with HTTP `422`.
- **`practice-data.csv` availability:** Verified present in the workspace root and identical to `mock-input.json`. Both original files are preserved untouched in `data/original/`.
- **No authentication / authorization:** Intentionally omitted because this is a local synthetic practice API with no real users, credentials, or external services. Do not deploy publicly or connect to real data as-is.
- **No delete endpoint:** Out of scope for the task brief (`create/list/status`). Use `python -m backend.scripts.seed --reset` to restore the 24 baseline records.
- **Single-process SQLite store:** Suitable for local review and small synthetic datasets, not concurrent multi-node production traffic.
- **Dependency warning:** Starlette 1.6.0 emits a non-blocking `StarletteDeprecationWarning` when `TestClient` uses `httpx` instead of `httpx2`.

---

## 6. Local Setup, Seed, Run & Test Commands

All commands below assume you start from the repository root (`App api/`).

### A. Backend Setup & Seed

```powershell
# Optional: create a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install backend dependencies
pip install -r backend/requirements.txt

# Copy local environment template (no secrets required)
Copy-Item .env.example .env

# Seed (or reset) data/working/applications.db from data/original/mock-input.json
python -m backend.scripts.seed --reset
```

### B. Run Both Frontend + Backend on One Localhost (Recommended)

```powershell
# Build the React frontend into frontend/dist
cd frontend
npm install
npm run build
cd ..

# Start FastAPI — serves BOTH the portal UI and the API on http://127.0.0.1:8000
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

- Portal UI: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`
- API endpoints: `http://127.0.0.1:8000/api/applications`

### C. Alternative: Run Frontend Dev Server Separately (Hot Reload)

```powershell
cd frontend
npm run dev
```

- Dev UI: `http://127.0.0.1:5173` (proxies `/api`, `/health`, `/docs`, `/redoc`, and `/openapi.json` to `http://127.0.0.1:8000`).

### D. Run Automated Tests & Regenerate Validation Evidence

```powershell
# Run automated API tests (uses isolated temporary SQLite databases)
python -m unittest backend.tests.test_api -v

# Or with pytest (if installed via backend/requirements.txt)
pytest backend/tests/test_api.py -v

# Regenerate raw logs & JSON smoke evidence under validations/evidence/
python -m backend.scripts.run_validation_evidence
```

---

## 7. Validation Summary

All **10 / 10** automated checks pass (`T01`–`T10`), including the three required rubric scenarios:

1. **Normal case (`T01`):** `POST /api/applications` (`201`), `GET /api/applications` (`total=25`), `GET /api/applications/APPLICATION-0025/status` (`200`).
2. **Empty / missing-input case (`T02`):** Empty JSON `{}`, missing `role`/`status`, and whitespace-only `submitted_date` return `422` without mutating the store.
3. **Constraint-violation cases (`T03`, `T04`, `T07`):** Invalid enums return `422`; duplicate `APPLICATION-0001` returns `409`; disallowed transition `closed` → `pending` returns `409`.

See [validations/VALIDATION_REPORT.md](validations/VALIDATION_REPORT.md) and [validations/validation-template.csv](validations/validation-template.csv) for full expected vs observed results and evidence links.
