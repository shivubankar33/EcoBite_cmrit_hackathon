"""Dedicated AI service orchestrating image validation, YOLO detection, optional Gemini Vision dish naming, and preview storage."""

from __future__ import annotations

import base64
import json
import logging
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from fastapi import HTTPException, UploadFile, status

from app.ai.food_detector import (
    MODEL_SOURCE_INFO,
    FoodDetectionError,
    ModelUnavailableError,
    get_food_detector,
)
from app.core.config import settings
from app.schemas.ai import (
    DetectedFoodItemSchema,
    FoodAnalyzeResponse,
    ModelInfoSchema,
    SuggestedDraftSchema,
)
from app.schemas.producer import CATEGORY_LABELS
from app.services.storage_service import save_image_bytes, validate_and_read_image

logger = logging.getLogger("ecobite.ai")


def _build_suggested_draft(detections: list[DetectedFoodItemSchema]) -> SuggestedDraftSchema | None:
    if not detections:
        return None

    primary = detections[0]
    unique_names: list[str] = []
    for item in detections:
        if item.food_name not in unique_names:
            unique_names.append(item.food_name)

    if len(unique_names) == 1:
        suggested_name = unique_names[0]
        desc = (
            f"AI-detected item: {unique_names[0]}. "
            "Please verify quantity, freshness, allergens, and pickup details before publishing."
        )
    else:
        top_names = ", ".join(unique_names[:4])
        name_set = {name.lower() for name in unique_names}
        if "rice" in name_set and ("chicken duck" in name_set or "chicken" in name_set):
            suggested_name = "Chicken & Rice (Biryani / Bowl)"
        elif "rice" in name_set and "fried meat" in name_set:
            suggested_name = "Meat & Rice Meal"
        elif "rice" in name_set and "egg" in name_set:
            suggested_name = "Egg Fried Rice / Rice Bowl"
        elif primary.food_name.lower() == "rice":
            garnishes = " & ".join(unique_names[1:3])
            suggested_name = f"Rice Dish ({garnishes})"
        elif len(unique_names) == 2:
            suggested_name = f"{unique_names[0]} & {unique_names[1]}"
        else:
            suggested_name = f"{unique_names[0]}, {unique_names[1]} & {unique_names[2]}"

        desc = (
            f"AI-detected food items: {top_names}. "
            "Edit the dish name if needed (e.g., Chicken Biryani) and verify contents, freshness, allergens, and pickup details before publishing."
        )

    return SuggestedDraftSchema(
        food_name=suggested_name[:180],
        category=primary.category_key,
        category_label=primary.category,
        description=desc,
    )


def _identify_food_with_gemini(raw_bytes: bytes, content_type: str) -> dict | None:
    """Use Gemini Vision (when GEMINI_API_KEY is configured) to identify the exact dish name.

    Returns a dict with keys: is_edible_food (bool), food_name (str), category (str), description (str),
    or None if Gemini is not configured or fails.
    """
    api_key = settings.GEMINI_API_KEY.strip()
    if not api_key:
        return None

    allowed_categories = ", ".join(CATEGORY_LABELS.keys())
    prompt = (
        "Analyze this uploaded image for a surplus food rescue marketplace. "
        "Only identify edible food items to eat. "
        "If the image does NOT show edible food to eat (for example: non-food objects, people, receipts, empty plates, scenery, or pure drinks), "
        "set is_edible_food to false and food_name to an empty string. "
        "If it DOES show edible food to eat, provide the exact, specific dish or food name "
        "(for example: 'Chicken Biryani', 'Masala Dosa', 'Artisan Sourdough Bread', 'Fresh Apples', 'Margherita Pizza'). "
        f"Choose category strictly from: {allowed_categories}. "
        "Write a concise 1-sentence description of the visible food without making freshness, shelf-life, nutrition, or allergen safety claims. "
        "Return JSON only with keys: is_edible_food (boolean), food_name (string), category (string), description (string)."
    )

    b64_image = base64.b64encode(raw_bytes).decode("ascii")
    mime = content_type if content_type in {"image/jpeg", "image/png", "image/webp"} else "image/jpeg"
    request_body = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime, "data": b64_image}},
                ]
            }
        ],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.1,
        },
    }

    model = quote((settings.GEMINI_MODEL or "gemini-2.5-flash").strip(), safe="-.")
    req = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps(request_body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )

    try:
        with urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        text = payload["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            return None
        is_edible = bool(parsed.get("is_edible_food", True))
        food_name = str(parsed.get("food_name") or "").strip()
        category = str(parsed.get("category") or "other").strip().lower()
        if category not in CATEGORY_LABELS:
            category = "other"
        description = str(parsed.get("description") or "").strip()
        return {
            "is_edible_food": is_edible,
            "food_name": food_name[:180],
            "category": category,
            "description": description,
        }
    except (URLError, TimeoutError, KeyError, IndexError, json.JSONDecodeError, ValueError) as exc:
        logger.warning("Gemini Vision food identification failed; falling back to local YOLO: %s", exc)
        return None


async def analyze_food_upload(file: UploadFile) -> FoodAnalyzeResponse:
    """Validate uploaded food image, run OpenCV + YOLO detection + optional Gemini Vision naming, and save preview."""
    raw_bytes, ext, content_type = await validate_and_read_image(file)

    try:
        detector = get_food_detector()
        analysis = detector.detect(raw_bytes)
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except FoodDetectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error during food image analysis.",
        ) from exc

    original_url, backend_name = save_image_bytes(
        raw_bytes,
        ext=ext,
        content_type=content_type,
    )
    annotated_url, _ = save_image_bytes(
        analysis.annotated_image_bytes,
        ext=".jpg",
        content_type="image/jpeg",
        subdir="ai_annotated",
    )

    detection_schemas = [
        DetectedFoodItemSchema(
            food_name=item.food_name,
            confidence=round(item.confidence, 2),
            category=item.category,
            category_key=item.category_key,
            bbox=item.bbox,
        )
        for item in analysis.detections
    ]

    gemini_result = _identify_food_with_gemini(raw_bytes, content_type)
    if gemini_result is not None:
        if not gemini_result["is_edible_food"]:
            return FoodAnalyzeResponse(
                success=True,
                detections=[],
                image_url=original_url,
                original_image_url=original_url,
                storage_backend=backend_name,
                image_width=analysis.image_width,
                image_height=analysis.image_height,
                suggested_draft=None,
                model_info=ModelInfoSchema(**MODEL_SOURCE_INFO),
                message="No edible food items detected in this image. Only food items to eat are analyzed for listings.",
            )

        if gemini_result["food_name"]:
            cat_key = gemini_result["category"]
            cat_label = CATEGORY_LABELS[cat_key]
            desc = gemini_result["description"] or f"AI-identified food: {gemini_result['food_name']}."
            desc = (
                f"{desc} Please verify quantity, freshness, allergens, and pickup details before publishing."
            )
            suggested_draft = SuggestedDraftSchema(
                food_name=gemini_result["food_name"],
                category=cat_key,
                category_label=cat_label,
                description=desc,
            )
            if not detection_schemas:
                detection_schemas = [
                    DetectedFoodItemSchema(
                        food_name=gemini_result["food_name"],
                        confidence=0.95,
                        category=cat_label,
                        category_key=cat_key,
                        bbox=[0, 0, analysis.image_width, analysis.image_height],
                    )
                ]
            return FoodAnalyzeResponse(
                success=True,
                detections=detection_schemas,
                image_url=annotated_url if analysis.detections else original_url,
                original_image_url=original_url,
                storage_backend=backend_name,
                image_width=analysis.image_width,
                image_height=analysis.image_height,
                suggested_draft=suggested_draft,
                model_info=ModelInfoSchema(**MODEL_SOURCE_INFO),
                message=f"Identified '{gemini_result['food_name']}' ({cat_label}). Review and edit details before creating a draft.",
            )

    suggested_draft = _build_suggested_draft(detection_schemas)
    message = (
        f"Detected {len(detection_schemas)} food item(s). Review and edit details before creating a draft."
        if detection_schemas
        else "No food items detected above the confidence threshold. You can enter listing details manually."
    )

    return FoodAnalyzeResponse(
        success=True,
        detections=detection_schemas,
        image_url=annotated_url,
        original_image_url=original_url,
        storage_backend=backend_name,
        image_width=analysis.image_width,
        image_height=analysis.image_height,
        suggested_draft=suggested_draft,
        model_info=ModelInfoSchema(**MODEL_SOURCE_INFO),
        message=message,
    )
