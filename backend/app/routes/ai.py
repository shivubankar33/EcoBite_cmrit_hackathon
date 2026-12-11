"""AI food recognition endpoints for EcoBite producers."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile

from app.core.deps import require_producer
from app.models.user import User
from app.schemas.ai import FoodAnalyzeResponse
from app.services.ai_service import analyze_food_upload

router = APIRouter(prefix="/ai", tags=["AI Food Recognition"])


@router.post(
    "/analyze-food",
    response_model=FoodAnalyzeResponse,
    summary="Analyze an uploaded food photo using OpenCV + YOLO food recognition",
)
async def analyze_food_route(
    file: UploadFile = File(...),
    _current_user: User = Depends(require_producer),
) -> FoodAnalyzeResponse:
    """Detect food items, return confidence scores, and generate an annotated bounding-box preview."""
    return await analyze_food_upload(file)
