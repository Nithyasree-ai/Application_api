export type ApplicationRole = "owner" | "agent" | "requester";
export type ApplicationStatus = "pending" | "open" | "closed";
export type ReviewerRole = "recruiter" | "viewer";

export const APPLICATION_ROLES: readonly ApplicationRole[] = [
  "owner",
  "agent",
  "requester",
];

export const APPLICATION_STATUSES: readonly ApplicationStatus[] = [
  "pending",
  "open",
  "closed",
];

export const REVIEWER_ROLES: readonly ReviewerRole[] = ["recruiter", "viewer"];

export interface ApplicationRecord {
  application_id: string;
  role: ApplicationRole;
  status: ApplicationStatus;
  submitted_date: string;
  reviewer_role: ReviewerRole;
}

export interface ApplicationListResponse {
  items: ApplicationRecord[];
  total: number;
  filters: {
    status: ApplicationStatus | null;
    role: ApplicationRole | null;
    reviewer_role: ReviewerRole | null;
  };
  dataset_notice: string;
}

export interface ApplicationStatusResponse extends ApplicationRecord {
  allowed_next_statuses: ApplicationStatus[];
  dataset_notice: string;
}

export interface ApplicationFilters {
  status: ApplicationStatus | "";
  role: ApplicationRole | "";
  reviewer_role: ReviewerRole | "";
}

export interface StatusUpdatePayload {
  status?: ApplicationStatus;
  reviewer_role?: ReviewerRole;
}

export interface HealthResponse {
  status: string;
  service: string;
  environment: string;
  dataset_label: string;
  total_applications: number;
  working_store: string;
}
