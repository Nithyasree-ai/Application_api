import type {
  ApplicationFilters,
  ApplicationListResponse,
  ApplicationRecord,
  ApplicationStatusResponse,
  HealthResponse,
  StatusUpdatePayload,
} from "./types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");

function buildUrl(path: string): string {
  return `${API_BASE}${path}`;
}

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as {
      detail?: string | Array<{ loc?: Array<string | number>; msg?: string }>;
    };
    if (typeof body.detail === "string") {
      return body.detail;
    }
    if (Array.isArray(body.detail) && body.detail.length > 0) {
      return body.detail
        .map((err) => {
          const field = err.loc?.slice(1).join(".") || "input";
          return `${field}: ${err.msg ?? "invalid value"}`;
        })
        .join("; ");
    }
  } catch {
    // Fallback to HTTP status text when response body is not JSON.
  }
  return `Request failed with HTTP ${response.status}`;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(buildUrl(path), {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  if (!response.ok) {
    throw new ApiError(response.status, await parseErrorDetail(response));
  }
  return (await response.json()) as T;
}

export async function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/health");
}

export async function listApplications(
  filters: ApplicationFilters,
): Promise<ApplicationListResponse> {
  const params = new URLSearchParams();
  if (filters.status) params.set("status", filters.status);
  if (filters.role) params.set("role", filters.role);
  if (filters.reviewer_role) params.set("reviewer_role", filters.reviewer_role);

  const query = params.toString();
  return requestJson<ApplicationListResponse>(
    query ? `/api/applications?${query}` : "/api/applications",
  );
}

export async function createApplication(
  payload: ApplicationRecord,
): Promise<ApplicationRecord> {
  return requestJson<ApplicationRecord>("/api/applications", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchApplicationStatus(
  applicationId: string,
): Promise<ApplicationStatusResponse> {
  return requestJson<ApplicationStatusResponse>(
    `/api/applications/${encodeURIComponent(applicationId)}/status`,
  );
}

export async function updateApplicationStatus(
  applicationId: string,
  payload: StatusUpdatePayload,
): Promise<ApplicationStatusResponse> {
  return requestJson<ApplicationStatusResponse>(
    `/api/applications/${encodeURIComponent(applicationId)}/status`,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    },
  );
}
