"""OpenCV + FoodSeg103 YOLOv8 ONNX food recognition detector for EcoBite.

Model Source & License:
- Repository: https://huggingface.co/magnusdtd/yolov8-foodseg103 (`yolov8_foodseg103.onnx`)
- Base Architecture: Ultralytics YOLOv8n-seg (768x768, 104 classes = background + 103 FoodSeg103 classes)
- Dataset: FoodSeg103 benchmark (103 ingredient/food classes)
- License: Apache-2.0 (Hugging Face model card) / AGPL-3.0 (Ultralytics YOLOv8 embedded metadata)
"""

from __future__ import annotations

import ast
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import onnxruntime as ort

from app.core.config import settings
from app.schemas.producer import CATEGORY_LABELS

MODEL_SOURCE_INFO = {
    "name": "magnusdtd/yolov8-foodseg103 (YOLOv8n-seg ONNX)",
    "source_url": "https://huggingface.co/magnusdtd/yolov8-foodseg103",
    "dataset": "FoodSeg103 (103 food classes + background)",
    "license": "Apache-2.0 (model card) / AGPL-3.0 (Ultralytics YOLOv8 architecture)",
    "safety_notice": (
        "AI image recognition assists drafting only and does not establish "
        "food safety, freshness, expiration status, or allergen information."
    ),
}

# Non-food classes found in generic COCO models that must be rejected during label verification.
_GENERIC_COCO_NON_FOOD_MARKERS = {"person", "bicycle", "car", "motorcycle", "airplane", "bus", "train"}

# Exclude background, generic catch-all, and non-solid beverage classes so only edible food items to eat are analyzed.
_EXCLUDED_NON_EDIBLE_LABELS = {
    "background",
    "other ingredients",
    "wine",
    "coffee",
    "tea",
    "juice",
    "milk",
    "milkshake",
}

# Complete mapping of all 103 FoodSeg103 labels to EcoBite canonical category keys.
FOODSEG103_CATEGORY_MAP: dict[str, str] = {
    # Bakery products
    "bread": "bakery",
    "cake": "bakery",
    "biscuit": "bakery",
    "egg tart": "bakery",
    "pie": "bakery",
    "hanamaki baozi": "bakery",
    # Fruits
    "apple": "fruits",
    "apricot": "fruits",
    "avocado": "fruits",
    "banana": "fruits",
    "blueberry": "fruits",
    "cherry": "fruits",
    "date": "fruits",
    "dried cranberries": "fruits",
    "fig": "fruits",
    "grape": "fruits",
    "kiwi": "fruits",
    "lemon": "fruits",
    "mango": "fruits",
    "melon": "fruits",
    "orange": "fruits",
    "peach": "fruits",
    "pear": "fruits",
    "pineapple": "fruits",
    "raspberry": "fruits",
    "strawberry": "fruits",
    "watermelon": "fruits",
    # Vegetables
    "asparagus": "vegetables",
    "bamboo shoots": "vegetables",
    "bean sprouts": "vegetables",
    "broccoli": "vegetables",
    "cabbage": "vegetables",
    "carrot": "vegetables",
    "cauliflower": "vegetables",
    "celery stick": "vegetables",
    "cilantro mint": "vegetables",
    "corn": "vegetables",
    "cucumber": "vegetables",
    "eggplant": "vegetables",
    "enoki mushroom": "vegetables",
    "french beans": "vegetables",
    "garlic": "vegetables",
    "ginger": "vegetables",
    "green beans": "vegetables",
    "kelp": "vegetables",
    "king oyster mushroom": "vegetables",
    "lettuce": "vegetables",
    "okra": "vegetables",
    "onion": "vegetables",
    "oyster mushroom": "vegetables",
    "pepper": "vegetables",
    "potato": "vegetables",
    "pumpkin": "vegetables",
    "rape": "vegetables",
    "seaweed": "vegetables",
    "shiitake": "vegetables",
    "snow peas": "vegetables",
    "spring onion": "vegetables",
    "tomato": "vegetables",
    "white button mushroom": "vegetables",
    "white radish": "vegetables",
    # Cooked meals
    "chicken duck": "cooked_meals",
    "crab": "cooked_meals",
    "fish": "cooked_meals",
    "french fries": "cooked_meals",
    "fried meat": "cooked_meals",
    "hamburg": "cooked_meals",
    "lamb": "cooked_meals",
    "noodles": "cooked_meals",
    "pasta": "cooked_meals",
    "pizza": "cooked_meals",
    "pork": "cooked_meals",
    "rice": "cooked_meals",
    "salad": "cooked_meals",
    "sausage": "cooked_meals",
    "shellfish": "cooked_meals",
    "shrimp": "cooked_meals",
    "soup": "cooked_meals",
    "steak": "cooked_meals",
    "wonton dumplings": "cooked_meals",
    # Dairy products
    "cheese butter": "dairy",
    "ice cream": "dairy",
    "milk": "dairy",
    "milkshake": "dairy",
    "pudding": "dairy",
    # Grocery products
    "almond": "grocery",
    "cashew": "grocery",
    "coffee": "grocery",
    "egg": "grocery",
    "juice": "grocery",
    "olives": "grocery",
    "peanut": "grocery",
    "red beans": "grocery",
    "sauce": "grocery",
    "soy": "grocery",
    "tea": "grocery",
    "tofu": "grocery",
    "walnut": "grocery",
    # Other surplus food
    "candy": "other",
    "chocolate": "other",
    "other ingredients": "other",
    "popcorn": "other",
    "wine": "other",
}

_BOX_PALETTE_BGR = [
    (74, 108, 0),    # EcoBite secondary emerald (#006C4A)
    (29, 45, 1),     # EcoBite primary forest (#012D1D)
    (117, 164, 37),  # Rich leaf green
    (9, 83, 180),    # Warm amber accent
    (47, 48, 90),    # Earthy terracotta
]


class FoodDetectionError(Exception):
    """Raised when image decoding or YOLO food inference fails."""


class ModelUnavailableError(FoodDetectionError):
    """Raised when the pretrained food detection model cannot be loaded or fails label verification."""


@dataclass
class DetectedFoodItem:
    """Single detected food region with mapped EcoBite category."""

    food_name: str
    raw_label: str
    confidence: float
    category_key: str
    category: str
    bbox: list[int]


@dataclass
class FoodAnalysisOutput:
    """Structured OpenCV + YOLO detection result including annotated JPEG image bytes."""

    detections: list[DetectedFoodItem]
    annotated_image_bytes: bytes
    image_width: int
    image_height: int


def _format_food_name(raw_label: str) -> str:
    cleaned = " ".join(raw_label.strip().split())
    if cleaned.lower() == "hamburg":
        return "Burger"
    if cleaned.lower() == "hanamaki baozi":
        return "Steamed Bun / Baozi"
    if cleaned.lower() == "cheese butter":
        return "Cheese / Butter"
    if cleaned.lower() == "chicken duck":
        return "Poultry (Chicken / Duck)"
    return cleaned.title()


def map_label_to_category(raw_label: str) -> tuple[str, str]:
    """Map a verified FoodSeg103 label to EcoBite (category_key, display_label)."""
    normalized = " ".join(raw_label.strip().lower().split())
    category_key = FOODSEG103_CATEGORY_MAP.get(normalized, "other")
    return category_key, CATEGORY_LABELS[category_key]


def resolve_model_path() -> Path:
    """Resolve the configured YOLO ONNX model path relative to the backend root."""
    configured = Path(settings.YOLO_MODEL_PATH)
    if configured.is_absolute():
        return configured
    backend_root = Path(__file__).resolve().parents[2]
    return backend_root / configured


def verify_model_labels(session: ort.InferenceSession) -> dict[int, str]:
    """Verify embedded ONNX class labels belong to a food-trained model, not generic COCO."""
    meta = session.get_modelmeta().custom_metadata_map
    raw_names = meta.get("names")
    if not raw_names:
        raise ModelUnavailableError("Food detection model is missing embedded class label metadata.")

    try:
        parsed = ast.literal_eval(raw_names)
    except (ValueError, SyntaxError) as exc:
        raise ModelUnavailableError("Failed to parse class label metadata from food model.") from exc

    if not isinstance(parsed, dict) or len(parsed) < 20:
        raise ModelUnavailableError("Model class label dictionary is invalid or incomplete.")

    normalized_names: dict[int, str] = {int(k): str(v).strip() for k, v in parsed.items()}
    lower_label_set = {label.lower() for label in normalized_names.values()}

    if _GENERIC_COCO_NON_FOOD_MARKERS & lower_label_set:
        raise ModelUnavailableError(
            "Loaded model contains generic non-food COCO labels; refusing to use non-food model."
        )

    expected_food_markers = {"apple", "banana", "bread", "pizza", "carrot"}
    if not expected_food_markers.issubset(lower_label_set):
        raise ModelUnavailableError(
            "Model class label verification failed: expected FoodSeg103 food classes were not found."
        )

    # Confirm ONNX output tensor dimensions accommodate 4 box coords + num_classes (+ 32 mask coeffs)
    outputs = session.get_outputs()
    if not outputs or len(outputs[0].shape) != 3:
        raise ModelUnavailableError("Unexpected ONNX output tensor shape for YOLO detector.")

    channel_dim = outputs[0].shape[1]
    if isinstance(channel_dim, int) and channel_dim < 4 + len(normalized_names):
        raise ModelUnavailableError(
            f"Model output channels ({channel_dim}) do not match {len(normalized_names)} verified classes."
        )

    return normalized_names


class FoodDetector:
    """OpenCV + ONNX Runtime food detection wrapper using a verified FoodSeg103 YOLO model."""

    def __init__(self, model_path: Path | None = None) -> None:
        self.model_path = model_path or resolve_model_path()
        if not self.model_path.exists():
            raise ModelUnavailableError(
                f"Pretrained food detection weights not found at '{self.model_path}'."
            )

        try:
            self.session = ort.InferenceSession(
                str(self.model_path),
                providers=["CPUExecutionProvider"],
            )
        except Exception as exc:
            raise ModelUnavailableError(f"Failed to initialize ONNX food model: {exc}") from exc

        self.class_names = verify_model_labels(self.session)
        self.num_classes = len(self.class_names)

        input_meta = self.session.get_inputs()[0]
        self.input_name = input_meta.name
        shape = input_meta.shape
        self.input_height = int(shape[2]) if isinstance(shape[2], int) else 768
        self.input_width = int(shape[3]) if isinstance(shape[3], int) else 768

    @staticmethod
    def decode_image(image_bytes: bytes) -> np.ndarray:
        """Decode raw image bytes with OpenCV and validate dimensions."""
        if not image_bytes:
            raise FoodDetectionError("Uploaded image file is empty.")
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if bgr is None or bgr.size == 0:
            raise FoodDetectionError("Could not decode image. Ensure the file is a valid JPG, PNG, or WebP.")
        return bgr

    def preprocess(self, bgr_image: np.ndarray) -> tuple[np.ndarray, float, int, int]:
        """Letterbox-resize, BGR->RGB convert, and normalize image to NCHW float32 tensor."""
        orig_h, orig_w = bgr_image.shape[:2]
        scale = min(self.input_width / orig_w, self.input_height / orig_h)
        new_w = int(round(orig_w * scale))
        new_h = int(round(orig_h * scale))

        resized = cv2.resize(bgr_image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        dw = (self.input_width - new_w) / 2.0
        dh = (self.input_height - new_h) / 2.0

        top = int(round(dh - 0.1))
        bottom = int(round(dh + 0.1))
        left = int(round(dw - 0.1))
        right = int(round(dw + 0.1))

        padded = cv2.copyMakeBorder(
            resized,
            top,
            bottom,
            left,
            right,
            cv2.BORDER_CONSTANT,
            value=(114, 114, 114),
        )
        # Guard against rare +/-1 rounding drift on odd dimensions
        if padded.shape[0] != self.input_height or padded.shape[1] != self.input_width:
            padded = cv2.resize(
                padded,
                (self.input_width, self.input_height),
                interpolation=cv2.INTER_LINEAR,
            )

        rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        chw = np.transpose(rgb, (2, 0, 1))
        tensor = np.ascontiguousarray(chw[None, ...])
        return tensor, scale, left, top

    def detect(
        self,
        image_bytes: bytes,
        *,
        conf_threshold: float | None = None,
        iou_threshold: float | None = None,
        max_detections: int = 12,
    ) -> FoodAnalysisOutput:
        """Run OpenCV preprocessing + ONNX YOLO inference and render bounding-box preview."""
        conf_thresh = conf_threshold if conf_threshold is not None else settings.AI_CONFIDENCE_THRESHOLD
        iou_thresh = iou_threshold if iou_threshold is not None else settings.AI_NMS_IOU_THRESHOLD

        bgr_image = self.decode_image(image_bytes)
        orig_h, orig_w = bgr_image.shape[:2]
        input_tensor, scale, pad_left, pad_top = self.preprocess(bgr_image)

        try:
            outputs = self.session.run(None, {self.input_name: input_tensor})
        except Exception as exc:
            raise FoodDetectionError(f"Food detection inference failed: {exc}") from exc

        # output0 shape: (1, 4 + num_classes + 32, num_proposals) -> transpose to (num_proposals, C)
        raw_preds = np.asarray(outputs[0])[0].T
        boxes_cxcywh = raw_preds[:, :4]
        class_scores = raw_preds[:, 4 : 4 + self.num_classes]

        best_class_ids = np.argmax(class_scores, axis=1)
        best_scores = class_scores[np.arange(len(best_class_ids)), best_class_ids]

        # Exclude class 0 ('background') and filter by confidence threshold
        keep_mask = (best_scores >= conf_thresh) & (best_class_ids != 0)
        filtered_boxes = boxes_cxcywh[keep_mask]
        filtered_ids = best_class_ids[keep_mask]
        filtered_scores = best_scores[keep_mask]

        detections: list[DetectedFoodItem] = []
        annotated = bgr_image.copy()

        if len(filtered_boxes) > 0:
            nms_boxes: list[list[float]] = []
            xyxy_boxes: list[list[int]] = []

            for cx, cy, bw, bh in filtered_boxes:
                x1 = max(0, min(orig_w - 1, int(round((cx - bw / 2.0 - pad_left) / scale))))
                y1 = max(0, min(orig_h - 1, int(round((cy - bh / 2.0 - pad_top) / scale))))
                x2 = max(0, min(orig_w - 1, int(round((cx + bw / 2.0 - pad_left) / scale))))
                y2 = max(0, min(orig_h - 1, int(round((cy + bh / 2.0 - pad_top) / scale))))
                box_w = max(1, x2 - x1)
                box_h = max(1, y2 - y1)
                nms_boxes.append([float(x1), float(y1), float(box_w), float(box_h)])
                xyxy_boxes.append([x1, y1, x2, y2])

            indices = cv2.dnn.NMSBoxes(
                nms_boxes,
                filtered_scores.tolist(),
                float(conf_thresh),
                float(iou_thresh),
            )

            if len(indices) > 0:
                flat_indices = np.asarray(indices).flatten().tolist()
                flat_indices.sort(key=lambda idx: float(filtered_scores[idx]), reverse=True)

                for rank, idx in enumerate(flat_indices[:max_detections]):
                    cls_id = int(filtered_ids[idx])
                    raw_label = self.class_names.get(cls_id, "other ingredients")
                    if raw_label.strip().lower() in _EXCLUDED_NON_EDIBLE_LABELS:
                        continue
                    score = round(float(filtered_scores[idx]), 4)
                    bbox = xyxy_boxes[idx]
                    category_key, category_label = map_label_to_category(raw_label)
                    pretty_name = _format_food_name(raw_label)

                    detections.append(
                        DetectedFoodItem(
                            food_name=pretty_name,
                            raw_label=raw_label,
                            confidence=score,
                            category_key=category_key,
                            category=category_label,
                            bbox=bbox,
                        )
                    )

                    color = _BOX_PALETTE_BGR[rank % len(_BOX_PALETTE_BGR)]
                    self._draw_detection_box(annotated, bbox, f"{pretty_name} {int(round(score * 100))}%", color)

        ok, encoded = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        if not ok:
            raise FoodDetectionError("Failed to encode annotated preview image.")

        return FoodAnalysisOutput(
            detections=detections,
            annotated_image_bytes=encoded.tobytes(),
            image_width=orig_w,
            image_height=orig_h,
        )

    @staticmethod
    def _draw_detection_box(
        image: np.ndarray,
        bbox: list[int],
        label_text: str,
        color: tuple[int, int, int],
    ) -> None:
        x1, y1, x2, y2 = bbox
        h, w = image.shape[:2]
        thickness = max(2, int(round(min(h, w) / 280)))
        cv2.rectangle(image, (x1, y1), (x2, y2), color, thickness)

        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.5, min(0.85, min(h, w) / 750.0))
        (text_w, text_h), baseline = cv2.getTextSize(label_text, font, font_scale, max(1, thickness - 1))

        label_y1 = max(0, y1 - text_h - baseline - 8)
        label_y2 = label_y1 + text_h + baseline + 8
        label_x2 = min(w, x1 + text_w + 12)

        cv2.rectangle(image, (x1, label_y1), (label_x2, label_y2), color, -1)
        cv2.putText(
            image,
            label_text,
            (x1 + 6, label_y2 - baseline - 4),
            font,
            font_scale,
            (255, 255, 255),
            max(1, thickness - 1),
            cv2.LINE_AA,
        )


_detector_lock = threading.Lock()
_detector_instance: FoodDetector | None = None


def get_food_detector() -> FoodDetector:
    """Return a cached thread-safe FoodDetector instance."""
    global _detector_instance
    if _detector_instance is None:
        with _detector_lock:
            if _detector_instance is None:
                _detector_instance = FoodDetector()
    return _detector_instance


def reset_food_detector_cache() -> None:
    """Reset cached FoodDetector (useful in tests)."""
    global _detector_instance
    with _detector_lock:
        _detector_instance = None
