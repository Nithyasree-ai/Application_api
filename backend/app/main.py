"""FastAPI entrypoint for Swynex Technologies — Curriculum V2 / Task 02 Application API."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import REPO_ROOT, Settings, get_settings
from .database import seed_database
from .repository import (
    ApplicationNotFoundError,
    ApplicationRepository,
    DuplicateApplicationError,
)
from .schemas import (
    ALLOWED_STATUS_TRANSITIONS,
    ApplicationCreate,
    ApplicationListResponse,
    ApplicationRecord,
    ApplicationRole,
    ApplicationStatus,
    ApplicationStatusResponse,
    ApplicationStatusUpdate,
    ErrorResponse,
    HealthResponse,
    ReviewerRole,
)


def _to_status_response(record: ApplicationRecord) -> ApplicationStatusResponse:
    current = ApplicationStatus(record.status)
    return ApplicationStatusResponse(
        application_id=record.application_id,
        role=record.role,
        status=record.status,
        submitted_date=record.submitted_date,
        reviewer_role=record.reviewer_role,
        allowed_next_statuses=list(ALLOWED_STATUS_TRANSITIONS[current]),
    )


def _format_working_store(settings: Settings) -> str:
    try:
        return settings.working_db_path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return settings.working_db_path.name


def create_app(settings_override: Optional[Settings] = None) -> FastAPI:
    """Application factory supporting isolated test databases via settings_override."""
    active_settings = settings_override or get_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        seed_database(
            active_settings.working_db_path,
            active_settings.original_data_path,
            reset=False,
        )
        yield

    application = FastAPI(
        title="Swynex Recruitment Portal — Application API",
        version="1.0.0",
        description=(
            "Curriculum V2 / Task 02 synthetic practice API for creating, listing, "
            "filtering, and updating fictional recruitment application records. "
            "All records are strictly synthetic; do not submit real PII or secrets."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(active_settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    def get_repo() -> ApplicationRepository:
        return ApplicationRepository(active_settings.working_db_path)

    @application.get(
        "/health",
        response_model=HealthResponse,
        tags=["System"],
        summary="Check API and working store health",
    )
    def health_check(repo: ApplicationRepository = Depends(get_repo)) -> HealthResponse:
        return HealthResponse(
            status="ok",
            service="swynex-application-api",
            environment=active_settings.app_env,
            dataset_label="SYNTHETIC / PRACTICE DATA",
            total_applications=repo.count(),
            working_store=_format_working_store(active_settings),
        )

    @application.post(
        "/api/applications",
        response_model=ApplicationRecord,
        status_code=status.HTTP_201_CREATED,
        tags=["Applications"],
        summary="Create a new synthetic application record",
        responses={
            409: {"model": ErrorResponse, "description": "Duplicate application_id"},
            422: {"description": "Missing field or schema/enum constraint violation"},
        },
    )
    def create_application(
        payload: ApplicationCreate,
        repo: ApplicationRepository = Depends(get_repo),
    ) -> ApplicationRecord:
        try:
            return repo.create(ApplicationRecord.model_validate(payload.model_dump()))
        except DuplicateApplicationError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc

    @application.get(
        "/api/applications",
        response_model=ApplicationListResponse,
        tags=["Applications"],
        summary="List synthetic applications with optional filters",
        responses={
            422: {"description": "Invalid enum filter value"},
        },
    )
    def list_applications(
        status_filter: Optional[ApplicationStatus] = Query(
            default=None,
            alias="status",
            description="Filter by status (pending, open, closed).",
        ),
        role_filter: Optional[ApplicationRole] = Query(
            default=None,
            alias="role",
            description="Filter by role (owner, agent, requester).",
        ),
        reviewer_role_filter: Optional[ReviewerRole] = Query(
            default=None,
            alias="reviewer_role",
            description="Filter by reviewer_role (recruiter, viewer).",
        ),
        repo: ApplicationRepository = Depends(get_repo),
    ) -> ApplicationListResponse:
        status_value = status_filter.value if status_filter is not None else None
        role_value = role_filter.value if role_filter is not None else None
        reviewer_value = (
            reviewer_role_filter.value if reviewer_role_filter is not None else None
        )

        items = repo.list_applications(
            status=status_value,
            role=role_value,
            reviewer_role=reviewer_value,
        )
        return ApplicationListResponse(
            items=items,
            total=len(items),
            filters={
                "status": status_value,
                "role": role_value,
                "reviewer_role": reviewer_value,
            },
        )

    @application.get(
        "/api/applications/{application_id}/status",
        response_model=ApplicationStatusResponse,
        tags=["Applications"],
        summary="Fetch status and metadata for one application",
        responses={
            404: {"model": ErrorResponse, "description": "Application not found"},
        },
    )
    def get_application_status(
        application_id: str,
        repo: ApplicationRepository = Depends(get_repo),
    ) -> ApplicationStatusResponse:
        record = repo.get_by_id(application_id)
        if record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Application '{application_id}' was not found.",
            )
        return _to_status_response(record)

    @application.patch(
        "/api/applications/{application_id}/status",
        response_model=ApplicationStatusResponse,
        tags=["Applications"],
        summary="Update status (and optionally reviewer_role) with transition validation",
        responses={
            404: {"model": ErrorResponse, "description": "Application not found"},
            409: {"model": ErrorResponse, "description": "Invalid status transition"},
            422: {"description": "Empty payload or invalid enum value"},
        },
    )
    def update_application_status(
        application_id: str,
        payload: ApplicationStatusUpdate,
        repo: ApplicationRepository = Depends(get_repo),
    ) -> ApplicationStatusResponse:
        existing = repo.get_by_id(application_id)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Application '{application_id}' was not found.",
            )

        current_status = ApplicationStatus(existing.status)
        next_status_str = payload.status if payload.status is not None else existing.status
        next_status = ApplicationStatus(next_status_str)
        next_reviewer_role = (
            payload.reviewer_role
            if payload.reviewer_role is not None
            else existing.reviewer_role
        )

        if next_status != current_status:
            allowed = ALLOWED_STATUS_TRANSITIONS[current_status]
            if next_status not in allowed:
                allowed_labels = ", ".join(item.value for item in allowed)
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Invalid status transition from '{current_status.value}' to "
                        f"'{next_status.value}'. Allowed next statuses: {allowed_labels}."
                    ),
                )

        try:
            updated = repo.update_status(
                application_id,
                status=next_status.value,
                reviewer_role=next_reviewer_role,
            )
        except ApplicationNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
        return _to_status_response(updated)

    frontend_dist_dir = (REPO_ROOT / "frontend" / "dist").resolve()
    assets_dir = frontend_dist_dir / "assets"
    index_file = frontend_dist_dir / "index.html"
    reserved_prefixes = ("api/", "docs", "redoc", "openapi.json", "health")

    if assets_dir.is_dir():
        application.mount(
            "/assets",
            StaticFiles(directory=str(assets_dir)),
            name="frontend-assets",
        )

    @application.get("/", include_in_schema=False)
    def serve_frontend_root():
        if index_file.is_file():
            return FileResponse(index_file)
        return JSONResponse(
            {
                "service": "swynex-application-api",
                "message": "Frontend build not found. Run 'cd frontend && npm run build' to serve UI here.",
                "docs": "/docs",
                "health": "/health",
            }
        )

    @application.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend_spa(full_path: str):
        if full_path in ("api", "health", "docs", "redoc", "openapi.json") or full_path.startswith(
            reserved_prefixes
        ):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found.")
        if index_file.is_file():
            candidate = (frontend_dist_dir / full_path).resolve()
            if candidate.is_file() and candidate.is_relative_to(frontend_dist_dir):
                return FileResponse(candidate)
            return FileResponse(index_file)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found.")

    return application


app = create_app()
