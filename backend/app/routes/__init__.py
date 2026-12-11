"""API v1 router aggregation."""

from fastapi import APIRouter

from app.routes.admin import router as admin_router
from app.routes.ai import router as ai_router
from app.routes.carbon import router as carbon_router
from app.routes.auth import router as auth_router
from app.routes.consumer import router as consumer_router
from app.routes.health import router as health_router
from app.routes.portals import router as portals_router
from app.routes.producer import router as producer_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(portals_router)
api_router.include_router(admin_router)
api_router.include_router(producer_router)
api_router.include_router(consumer_router)
api_router.include_router(ai_router)
api_router.include_router(carbon_router)
