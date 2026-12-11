"""Health check routes for API and PostgreSQL verification."""

from fastapi import APIRouter

from app.core.config import settings
from app.core.database import check_database_connection
from app.schemas.health import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Check API and database health")
def get_health() -> HealthResponse:
    """Return service metadata, database status, and non-secret configuration readiness."""
    _, db_status = check_database_connection()
    return HealthResponse(
        status="ok",
        app=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.APP_ENV,
        database=db_status,
        google_maps_server_configured=bool(settings.resolved_google_maps_server_key),
    )
