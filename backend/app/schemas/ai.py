"""Pydantic schemas for OpenCV + YOLO food recognition responses."""

from __future__ import annotations

from pydantic import BaseModel


class DetectedFoodItemSchema(BaseModel):
    """Single recognized food item returned by the YOLO food detector."""

    food_name: str
    confidence: float
    category: str
    category_key: str
    bbox: list[int]


class SuggestedDraftSchema(BaseModel):
    """Suggested listing metadata generated solely from actual model detections."""

    food_name: str
    category: str
    category_label: str
    description: str


class ModelInfoSchema(BaseModel):
    """Model provenance, license, and responsible-AI disclaimer."""

    name: str
    source_url: str
    dataset: str
    license: str
    safety_notice: str


class FoodAnalyzeResponse(BaseModel):
    """Response payload returned by POST /api/ai/analyze-food."""

    success: bool
    detections: list[DetectedFoodItemSchema]
    image_url: str
    original_image_url: str
    storage_backend: str
    image_width: int
    image_height: int
    suggested_draft: SuggestedDraftSchema | None
    model_info: ModelInfoSchema
    message: str
