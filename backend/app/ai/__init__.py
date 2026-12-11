"""AI food detection package using OpenCV and a FoodSeg103-trained YOLOv8 ONNX model."""

from app.ai.food_detector import (
    FOODSEG103_CATEGORY_MAP,
    MODEL_SOURCE_INFO,
    DetectedFoodItem,
    FoodAnalysisOutput,
    FoodDetectionError,
    FoodDetector,
    ModelUnavailableError,
    get_food_detector,
    map_label_to_category,
    reset_food_detector_cache,
    verify_model_labels,
)

__all__ = [
    "FOODSEG103_CATEGORY_MAP",
    "MODEL_SOURCE_INFO",
    "DetectedFoodItem",
    "FoodAnalysisOutput",
    "FoodDetectionError",
    "FoodDetector",
    "ModelUnavailableError",
    "get_food_detector",
    "map_label_to_category",
    "reset_food_detector_cache",
    "verify_model_labels",
]
