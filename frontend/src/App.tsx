import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  ApiError,
  createApplication,
  fetchApplicationStatus,
  fetchHealth,
  listApplications,
  updateApplicationStatus,
} from "./api";
import {
  APPLICATION_ROLES,
  APPLICATION_STATUSES,
  REVIEWER_ROLES,
  type ApplicationFilters,
  type ApplicationRecord,
  type ApplicationRole,
  type ApplicationStatus,
  type ApplicationStatusResponse,
  type HealthResponse,
  type ReviewerRole,
} from "./types";

const INITIAL_FILTERS: ApplicationFilters = {
  status: "",
  role: "",
  reviewer_role: "",
};

const INITIAL_CREATE_FORM: ApplicationRecord = {
  application_id: "",
  role: "requester",
  status: "pending",
  submitted_date: "Submitted Date 6",
  reviewer_role: "recruiter",
};

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string>("");

  const [applications, setApplications] = useState<ApplicationRecord[]>([]);
  const [filters, setFilters] = useState<ApplicationFilters>(INITIAL_FILTERS);
  const [loadingList, setLoadingList] = useState<boolean>(false);
  const [listError, setListError] = useState<string>("");

  const [selectedId, setSelectedId] = useState<string>("");
  const [selectedDetail, setSelectedDetail] =
    useState<ApplicationStatusResponse | null>(null);
  const [loadingDetail, setLoadingDetail] = useState<boolean>(false);
  const [patchStatus, setPatchStatus] = useState<ApplicationStatus>("pending");
  const [patchReviewer, setPatchReviewer] = useState<ReviewerRole>("recruiter");
  const [patchSubmitting, setPatchSubmitting] = useState<boolean>(false);
  const [patchFeedback, setPatchFeedback] = useState<{
    kind: "ok" | "err";
    text: string;
  } | null>(null);

  const [createForm, setCreateForm] =
    useState<ApplicationRecord>(INITIAL_CREATE_FORM);
  const [createSubmitting, setCreateSubmitting] = useState<boolean>(false);
  const [createFeedback, setCreateFeedback] = useState<{
    kind: "ok" | "err";
    text: string;
  } | null>(null);

  const loadHealth = useCallback(async () => {
    try {
      const data = await fetchHealth();
      setHealth(data);
      setHealthError("");
    } catch (error) {
      setHealth(null);
      setHealthError(
        error instanceof Error ? error.message : "Backend API unreachable",
      );
    }
  }, []);

  const loadApplications = useCallback(
    async (activeFilters: ApplicationFilters) => {
      setLoadingList(true);
      setListError("");
      try {
        const data = await listApplications(activeFilters);
        setApplications(data.items);
      } catch (error) {
        setListError(
          error instanceof Error ? error.message : "Failed to load applications",
        );
      } finally {
        setLoadingList(false);
      }
    },
    [],
  );

  const inspectApplication = useCallback(async (applicationId: string) => {
    setSelectedId(applicationId);
    setLoadingDetail(true);
    setPatchFeedback(null);
    try {
      const detail = await fetchApplicationStatus(applicationId);
      setSelectedDetail(detail);
      setPatchStatus(detail.status);
      setPatchReviewer(detail.reviewer_role);
    } catch (error) {
      setSelectedDetail(null);
      setPatchFeedback({
        kind: "err",
        text:
          error instanceof Error
            ? error.message
            : "Could not load application status.",
      });
    } finally {
      setLoadingDetail(false);
    }
  }, []);

  useEffect(() => {
    void loadHealth();
  }, [loadHealth]);

  useEffect(() => {
    void loadApplications(filters);
  }, [filters, loadApplications]);

  const counts = useMemo(() => {
    return applications.reduce(
      (acc, row) => {
        acc[row.status] += 1;
        return acc;
      },
      { pending: 0, open: 0, closed: 0 },
    );
  }, [applications]);

  async function handleCreateSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setCreateSubmitting(true);
    setCreateFeedback(null);
    try {
      const created = await createApplication({
        application_id: createForm.application_id.trim(),
        role: createForm.role,
        status: createForm.status,
        submitted_date: createForm.submitted_date,
        reviewer_role: createForm.reviewer_role,
      });
      setCreateFeedback({
        kind: "ok",
        text: `Created ${created.application_id} (HTTP 201).`,
      });
      setCreateForm((prev) => ({ ...prev, application_id: "" }));
      await Promise.all([
        loadApplications(filters),
        loadHealth(),
        inspectApplication(created.application_id),
      ]);
    } catch (error) {
      const msg =
        error instanceof ApiError
          ? `HTTP ${error.status}: ${error.message}`
          : error instanceof Error
            ? error.message
            : "Failed to create application.";
      setCreateFeedback({ kind: "err", text: msg });
    } finally {
      setCreateSubmitting(false);
    }
  }

  async function handlePatchSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedDetail) return;
    setPatchSubmitting(true);
    setPatchFeedback(null);
    try {
      const updated = await updateApplicationStatus(
        selectedDetail.application_id,
        {
          status: patchStatus,
          reviewer_role: patchReviewer,
        },
      );
      setSelectedDetail(updated);
      setPatchFeedback({
        kind: "ok",
        text: `Updated ${updated.application_id} to status "${updated.status}" (${updated.reviewer_role}).`,
      });
      await Promise.all([loadApplications(filters), loadHealth()]);
    } catch (error) {
      const msg =
        error instanceof ApiError
          ? `HTTP ${error.status}: ${error.message}`
          : error instanceof Error
            ? error.message
            : "Failed to update status.";
      setPatchFeedback({ kind: "err", text: msg });
    } finally {
      setPatchSubmitting(false);
    }
  }

  const hasFilters = Boolean(
    filters.status || filters.role || filters.reviewer_role,
  );

  return (
    <>
      <div className="synthetic-banner" role="banner">
        SYNTHETIC / PRACTICE DATA — Simulated Swynex Recruitment Portal
        (Curriculum V2 / Task 02). Do not enter real PII, credentials, or
        production records.
      </div>

      <main className="page-shell">
        <header className="page-header">
          <div>
            <p className="eyebrow">Swynex Technologies · Curriculum V2 / Task 02</p>
            <h1>Application API Portal</h1>
            <p className="subtitle">
              Create, filter, inspect, and update synthetic application records
              backed by FastAPI &amp; SQLite.
            </p>
          </div>

          <div className="header-meta">
            <span
              className={`health-pill ${health ? "ok" : "err"}`}
              title={healthError || health?.working_store}
            >
              {health
                ? `API OK · ${health.total_applications} records`
                : "API Offline"}
            </span>
            <a
              className="docs-link"
              href="/docs"
              target="_blank"
              rel="noreferrer"
            >
              OpenAPI Docs
            </a>
          </div>
        </header>

        <section className="kpi-grid" aria-label="Filtered record summary">
          <div className="kpi-card">
            <div className="kpi-label">Shown Records</div>
            <div className="kpi-value">{applications.length}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Pending</div>
            <div className="kpi-value">{counts.pending}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Open</div>
            <div className="kpi-value">{counts.open}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Closed</div>
            <div className="kpi-value">{counts.closed}</div>
          </div>
        </section>

        <div className="workspace-grid">
          <section className="card" aria-labelledby="applications-heading">
            <div className="card-header">
              <h2 id="applications-heading">Applications</h2>
              <span className="count-tag">
                {loadingList ? "Loading…" : `${applications.length} matching`}
              </span>
            </div>

            <div className="filters-bar">
              <div className="field">
                <label htmlFor="filter-status">status</label>
                <select
                  id="filter-status"
                  value={filters.status}
                  onChange={(e) =>
                    setFilters((prev) => ({
                      ...prev,
                      status: e.target.value as ApplicationStatus | "",
                    }))
                  }
                >
                  <option value="">All statuses</option>
                  {APPLICATION_STATUSES.map((value) => (
                    <option key={value} value={value}>
                      {value}
                    </option>
                  ))}
                </select>
              </div>

              <div className="field">
                <label htmlFor="filter-role">role</label>
                <select
                  id="filter-role"
                  value={filters.role}
                  onChange={(e) =>
                    setFilters((prev) => ({
                      ...prev,
                      role: e.target.value as ApplicationRole | "",
                    }))
                  }
                >
                  <option value="">All roles</option>
                  {APPLICATION_ROLES.map((value) => (
                    <option key={value} value={value}>
                      {value}
                    </option>
                  ))}
                </select>
              </div>

              <div className="field">
                <label htmlFor="filter-reviewer">reviewer_role</label>
                <select
                  id="filter-reviewer"
                  value={filters.reviewer_role}
                  onChange={(e) =>
                    setFilters((prev) => ({
                      ...prev,
                      reviewer_role: e.target.value as ReviewerRole | "",
                    }))
                  }
                >
                  <option value="">All reviewers</option>
                  {REVIEWER_ROLES.map((value) => (
                    <option key={value} value={value}>
                      {value}
                    </option>
                  ))}
                </select>
              </div>

              <button
                type="button"
                className="btn btn-secondary"
                disabled={!hasFilters}
                onClick={() => setFilters(INITIAL_FILTERS)}
              >
                Reset
              </button>
            </div>

            {listError && (
              <div className="notice notice-err" role="alert">
                {listError}
              </div>
            )}

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>application_id</th>
                    <th>role</th>
                    <th>status</th>
                    <th>submitted_date</th>
                    <th>reviewer_role</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {applications.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="empty-cell">
                        {loadingList
                          ? "Fetching synthetic applications…"
                          : "No applications match the active filters."}
                      </td>
                    </tr>
                  ) : (
                    applications.map((row) => (
                      <tr
                        key={row.application_id}
                        className={
                          row.application_id === selectedId
                            ? "selected-row"
                            : undefined
                        }
                      >
                        <td className="mono">{row.application_id}</td>
                        <td>{row.role}</td>
                        <td>
                          <span className={`badge badge-${row.status}`}>
                            {row.status}
                          </span>
                        </td>
                        <td>{row.submitted_date}</td>
                        <td>{row.reviewer_role}</td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() =>
                              void inspectApplication(row.application_id)
                            }
                          >
                            Inspect
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>

          <div className="side-stack">
            <section className="card" aria-labelledby="inspector-heading">
              <div className="card-header">
                <h2 id="inspector-heading">Status Inspector &amp; Updater</h2>
              </div>

              {loadingDetail ? (
                <p className="helper-text">Loading application status…</p>
              ) : !selectedDetail ? (
                <p className="helper-text">
                  Select <strong>Inspect</strong> on any row to view metadata
                  from <code className="mono">/status</code> and update workflow
                  status.
                </p>
              ) : (
                <>
                  <dl className="meta-list">
                    <dt>application_id</dt>
                    <dd className="mono">{selectedDetail.application_id}</dd>
                    <dt>role</dt>
                    <dd>{selectedDetail.role}</dd>
                    <dt>status</dt>
                    <dd>
                      <span className={`badge badge-${selectedDetail.status}`}>
                        {selectedDetail.status}
                      </span>
                    </dd>
                    <dt>submitted_date</dt>
                    <dd>{selectedDetail.submitted_date}</dd>
                    <dt>reviewer_role</dt>
                    <dd>{selectedDetail.reviewer_role}</dd>
                    <dt>allowed_next</dt>
                    <dd>
                      {selectedDetail.allowed_next_statuses.join(", ")}
                    </dd>
                  </dl>

                  <form className="form-grid" onSubmit={handlePatchSubmit}>
                    <div className="form-row-2">
                      <div className="field">
                        <label htmlFor="patch-status">New status</label>
                        <select
                          id="patch-status"
                          value={patchStatus}
                          onChange={(e) =>
                            setPatchStatus(e.target.value as ApplicationStatus)
                          }
                        >
                          {APPLICATION_STATUSES.map((value) => (
                            <option key={value} value={value}>
                              {value}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="field">
                        <label htmlFor="patch-reviewer">reviewer_role</label>
                        <select
                          id="patch-reviewer"
                          value={patchReviewer}
                          onChange={(e) =>
                            setPatchReviewer(e.target.value as ReviewerRole)
                          }
                        >
                          {REVIEWER_ROLES.map((value) => (
                            <option key={value} value={value}>
                              {value}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>

                    <button
                      type="submit"
                      className="btn btn-primary"
                      disabled={patchSubmitting}
                    >
                      {patchSubmitting ? "Updating…" : "Update Status"}
                    </button>
                  </form>
                </>
              )}

              {patchFeedback && (
                <div
                  className={`notice ${
                    patchFeedback.kind === "ok" ? "notice-ok" : "notice-err"
                  }`}
                  role={patchFeedback.kind === "err" ? "alert" : "status"}
                >
                  {patchFeedback.text}
                </div>
              )}
            </section>

            <section className="card" aria-labelledby="create-heading">
              <div className="card-header">
                <h2 id="create-heading">Create Synthetic Application</h2>
              </div>

              <form className="form-grid" onSubmit={handleCreateSubmit}>
                <div className="field">
                  <label htmlFor="create-id">application_id</label>
                  <input
                    id="create-id"
                    type="text"
                    required
                    placeholder="APPLICATION-0025"
                    value={createForm.application_id}
                    onChange={(e) =>
                      setCreateForm((prev) => ({
                        ...prev,
                        application_id: e.target.value,
                      }))
                    }
                  />
                </div>

                <div className="form-row-2">
                  <div className="field">
                    <label htmlFor="create-role">role</label>
                    <select
                      id="create-role"
                      value={createForm.role}
                      onChange={(e) =>
                        setCreateForm((prev) => ({
                          ...prev,
                          role: e.target.value as ApplicationRole,
                        }))
                      }
                    >
                      {APPLICATION_ROLES.map((value) => (
                        <option key={value} value={value}>
                          {value}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="field">
                    <label htmlFor="create-status">status</label>
                    <select
                      id="create-status"
                      value={createForm.status}
                      onChange={(e) =>
                        setCreateForm((prev) => ({
                          ...prev,
                          status: e.target.value as ApplicationStatus,
                        }))
                      }
                    >
                      {APPLICATION_STATUSES.map((value) => (
                        <option key={value} value={value}>
                          {value}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="form-row-2">
                  <div className="field">
                    <label htmlFor="create-date">submitted_date</label>
                    <input
                      id="create-date"
                      type="text"
                      required
                      placeholder="Submitted Date 6"
                      value={createForm.submitted_date}
                      onChange={(e) =>
                        setCreateForm((prev) => ({
                          ...prev,
                          submitted_date: e.target.value,
                        }))
                      }
                    />
                  </div>

                  <div className="field">
                    <label htmlFor="create-reviewer">reviewer_role</label>
                    <select
                      id="create-reviewer"
                      value={createForm.reviewer_role}
                      onChange={(e) =>
                        setCreateForm((prev) => ({
                          ...prev,
                          reviewer_role: e.target.value as ReviewerRole,
                        }))
                      }
                    >
                      {REVIEWER_ROLES.map((value) => (
                        <option key={value} value={value}>
                          {value}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={createSubmitting}
                >
                  {createSubmitting ? "Creating…" : "Create Record"}
                </button>
              </form>

              {createFeedback && (
                <div
                  className={`notice ${
                    createFeedback.kind === "ok" ? "notice-ok" : "notice-err"
                  }`}
                  role={createFeedback.kind === "err" ? "alert" : "status"}
                >
                  {createFeedback.text}
                </div>
              )}
            </section>
          </div>
        </div>
      </main>
    </>
  );
}
