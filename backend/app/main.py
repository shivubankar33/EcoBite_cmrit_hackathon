"""FastAPI application entrypoint for EcoBite."""

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.routes import api_router
from app.routes.ai import router as ai_router
from app.routes.maps import router as maps_router
from app.routes.pickup import router as pickup_router
from app.routes.recipes import router as recipes_router

_DEV_JWT_DEFAULT = "dev-only-ecobite-secret-key-change-in-production-32b"


def _configure_logging() -> logging.Logger:
    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    return logging.getLogger("ecobite.api")


logger = _configure_logging()


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    logger.info(
        "Starting %s v%s (env=%s, storage=%s)",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.APP_ENV,
        settings.STORAGE_BACKEND,
    )
    if settings.is_production:
        if settings.JWT_SECRET_KEY == _DEV_JWT_DEFAULT or len(settings.JWT_SECRET_KEY) < 32:
            logger.warning("Production security warning: JWT_SECRET_KEY should be a unique 32+ char secret.")
        if settings.STORAGE_BACKEND.lower().strip() == "local":
            logger.warning("Production storage warning: STORAGE_BACKEND is 'local'; use 'cloudinary' or 's3' on ephemeral hosts.")

    if settings.DATABASE_URL.startswith("sqlite"):
        from app.core.database import Base, engine
        import app.models  # noqa: F401

        Base.metadata.create_all(bind=engine, checkfirst=True)
        logger.info("Initialized SQLite schema for prototype/local mode.")

    if settings.ADMIN_BOOTSTRAP_EMAIL.strip() and settings.ADMIN_BOOTSTRAP_PASSWORD:
        try:
            from sqlalchemy import select
            from app.core.database import SessionLocal
            from app.models.user import User
            from app.schemas.auth import AdminCreateRequest
            from app.services.auth_service import create_admin_user

            email_norm = settings.ADMIN_BOOTSTRAP_EMAIL.strip().lower()
            with SessionLocal() as db:
                existing = db.scalar(select(User.id).where(User.email == email_norm))
                if existing is None:
                    create_admin_user(
                        db,
                        AdminCreateRequest(
                            name=settings.ADMIN_BOOTSTRAP_NAME.strip() or "EcoBite Admin",
                            email=email_norm,
                            password=settings.ADMIN_BOOTSTRAP_PASSWORD,
                        ),
                    )
                    logger.info("Bootstrapped initial admin account for %s", email_norm)
        except Exception as exc:
            logger.warning("Admin bootstrap skipped: %s", exc)
    yield


def create_application() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        lifespan=_lifespan,
        docs_url="/docs" if (not settings.is_production or settings.DEBUG) else None,
        redoc_url="/redoc" if (not settings.is_production or settings.DEBUG) else None,
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json"
        if (not settings.is_production or settings.DEBUG)
        else None,
    )

    @application.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info("%s %s -> %s (%.2fms)", request.method, request.url.path, response.status_code, duration_ms)
        return response

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    uploads_root = Path(__file__).resolve().parents[1] / "uploads"
    uploads_root.mkdir(parents=True, exist_ok=True)
    application.mount("/uploads", StaticFiles(directory=str(uploads_root)), name="uploads")

    application.include_router(api_router, prefix=settings.API_V1_PREFIX)
    application.include_router(ai_router, prefix="/api")
    application.include_router(maps_router, prefix="/api")
    application.include_router(pickup_router, prefix="/api")
    application.include_router(recipes_router, prefix="/api")

    @application.get("/", tags=["Root"])
    def read_root() -> dict[str, str]:
        return {
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "health": f"{settings.API_V1_PREFIX}/health",
        }

    return application


app = create_application()
