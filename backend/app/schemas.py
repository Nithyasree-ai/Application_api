"""Strict Pydantic schemas, enums, and workflow transition rules."""

from __future__ import annotations

from enum import Enum
import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

APPLICATION_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,63}$")


class ApplicationRole(str, Enum):
    owner = "owner"
    agent = "agent"
    requester = "requester"


class ApplicationStatus(str, Enum):
    pending = "pending"
    open = "open"
    closed = "closed"


class ReviewerRole(str, Enum):
    recruiter = "recruiter"
    viewer = "viewer"


ALLOWED_STATUS_TRANSITIONS: dict[ApplicationStatus, tuple[ApplicationStatus, ...]] = {
    ApplicationStatus.pending: (ApplicationStatus.open, ApplicationStatus.closed),
    ApplicationStatus.open: (ApplicationStatus.pending, ApplicationStatus.closed),
    ApplicationStatus.closed: (ApplicationStatus.open,),
}


class ApplicationRecord(BaseModel):
    """Exact 5-field synthetic application record matching the supplied baseline."""

    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    application_id: str = Field(
        ...,
        min_length=2,
        max_length=64,
        description="Synthetic unique identifier preserved as text (e.g., APPLICATION-0001).",
        examples=["APPLICATION-0025"],
    )
    role: ApplicationRole = Field(
        ...,
        description="Controlled applicant/actor role from the synthetic dataset.",
        examples=["owner"],
    )
    status: ApplicationStatus = Field(
        ...,
        description="Controlled application workflow status.",
        examples=["pending"],
    )
    submitted_date: str = Field(
        ...,
        min_length=1,
        max_length=64,
        description=(
            "Preserved verbatim as a non-empty string (e.g., 'Submitted Date 1' or an ISO date "
            "string). Missing/empty values are rejected rather than coerced."
        ),
        examples=["Submitted Date 1"],
    )
    reviewer_role: ReviewerRole = Field(
        ...,
        description="Controlled reviewer role assigned to the synthetic application.",
        examples=["recruiter"],
    )

    @field_validator("application_id", mode="before")
    @classmethod
    def validate_application_id(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        if value != value.strip() or not value:
            raise ValueError("application_id must be non-empty without leading or trailing spaces.")
        if not APPLICATION_ID_PATTERN.match(value):
            raise ValueError(
                "application_id must start with an alphanumeric character and contain only "
                "letters, digits, hyphens, or underscores (2-64 chars)."
            )
        return value

    @field_validator("submitted_date", mode="before")
    @classmethod
    def validate_submitted_date(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        if not value.strip():
            raise ValueError("submitted_date must be a non-empty string; empty values are not coerced.")
        return value


class ApplicationCreate(ApplicationRecord):
    """Request payload for POST /api/applications."""


class ApplicationListResponse(BaseModel):
    """Response wrapper for GET /api/applications."""

    items: list[ApplicationRecord]
    total: int
    filters: dict[str, Optional[str]]
    dataset_notice: str = "SYNTHETIC / PRACTICE DATA — no real PII or production records."


class ApplicationStatusResponse(BaseModel):
    """Response payload for GET and PATCH /api/applications/{application_id}/status."""

    application_id: str
    role: ApplicationRole
    status: ApplicationStatus
    submitted_date: str
    reviewer_role: ReviewerRole
    allowed_next_statuses: list[ApplicationStatus]
    dataset_notice: str = "SYNTHETIC / PRACTICE DATA — no real PII or production records."


class ApplicationStatusUpdate(BaseModel):
    """Request payload for PATCH /api/applications/{application_id}/status."""

    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    status: Optional[ApplicationStatus] = Field(
        default=None,
        description="New workflow status validated against allowed transitions.",
    )
    reviewer_role: Optional[ReviewerRole] = Field(
        default=None,
        description="Optional updated reviewer role.",
    )

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "ApplicationStatusUpdate":
        if self.status is None and self.reviewer_role is None:
            raise ValueError("Provide at least one field to update: 'status' or 'reviewer_role'.")
        return self


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    service: str
    environment: str
    dataset_label: str
    total_applications: int
    working_store: str


class ErrorResponse(BaseModel):
    """Consistent error body for documented HTTP errors."""

    detail: str
