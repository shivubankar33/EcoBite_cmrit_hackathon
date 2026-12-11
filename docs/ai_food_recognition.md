# EcoBite AI Food Recognition (OpenCV + YOLO ONNX)

## 1. Model Source, Architecture & License

- **Model Repository**: [`magnusdtd/yolov8-foodseg103`](https://huggingface.co/magnusdtd/yolov8-foodseg103) (`yolov8_foodseg103.onnx`, stored locally at `backend/app/ai/weights/food_yolo.onnx`)
- **Architecture**: Ultralytics `YOLOv8n-seg` exported to ONNX (`768 × 768` RGB input, 104 output classes = `background` + 103 food classes, 12,096 anchor proposals)
- **Training Dataset**: [FoodSeg103](https://xiongweiwu.github.io/foodseg103.html) (103 food ingredient classes)
- **License**:
  - Hugging Face model card declares **Apache-2.0**.
  - Embedded ONNX metadata (`custom_metadata_map['license']`) declares **AGPL-3.0 License** (inherited from Ultralytics YOLOv8). Any commercial or hosted redistribution should comply with AGPL-3.0 or replace weights with a permissively trained detector.
- **Label Verification**: Before inference, `verify_model_labels()` in `backend/app/ai/food_detector.py` inspects the ONNX `names` metadata, rejects generic non-food COCO-80 models (e.g., `person`, `car`, `bicycle`), and verifies the presence of FoodSeg103 classes and matching output tensor dimensions.

## 2. Real Food Image Evaluation Results

Evaluated via `backend/app/ai/food_detector.py` (`conf_threshold = 0.25`, `iou_threshold = 0.45`):

| Sample Image | Raw Model Detections (`confidence`) | Mapped EcoBite Category | Observation |
| :--- | :--- | :--- | :--- |
| `banana_fruit.jpg` | `Banana` (`0.99`) | `Fruits` | Accurate single-item detection |
| `vegetables.jpg` | `White Radish` (`0.97`), `Carrot` (`0.83`), `Cilantro Mint` (`0.82`), `Cucumber` (`0.67`), `Tomato` (`0.52`), `Cabbage` (`0.50`) | `Vegetables` | Strong multi-object vegetable detection |
| `bread_bakery.jpg` | `Steak` (`0.55`), `Bread` (`0.40`) | `Cooked meals`, `Bakery products` | Correctly found `Bread`, but dark baked sourdough crust triggered a false-positive `Steak` label |
| `pizza_meal.jpg` | `Pumpkin` (`0.43`), `Pizza` (`0.38`) | `Vegetables`, `Cooked meals` | Detected `Pizza`, with a false-positive `Pumpkin` on warm-toned cheese/crust |
| `apple.jpg` | `Grape` (`0.29`) | `Fruits` | Close-up dark red macro apple texture confused with `Grape` |

## 3. Documented Model Limitations & Responsible AI Guardrails

1. **Ingredient-Level vs. Packaged-Deal Bias**: FoodSeg103 was trained primarily on plated or raw ingredient photos. Sealed kraft boxes, opaque bags, or restaurant takeout containers cannot be inspected reliably.
2. **Visual Ambiguity & Lighting Sensitivity**: Dark baked crusts (sourdough vs. steak), close-up fruit macros (red apple vs. grape), and warm lighting can produce false positives or lower confidence scores.
3. **No Food Safety, Freshness, or Allergen Inference**: Computer vision **cannot** detect spoilage, bacterial contamination, temperature abuse, expiration dates, or hidden allergens (e.g., nuts, dairy, gluten).
4. **Mandatory Human-in-the-Loop Approval**: Every AI analysis only assists drafting. Producers must review, correct food names/categories, enter pricing, quantity, pickup windows, and expiry timestamps, and explicitly approve (`POST /api/v1/producer/listings/{id}/approve`) before a listing becomes active.
5. **No Fabricated Detections**: If inference yields zero detections or the model fails/is unavailable, the API returns an empty `detections` list (`[]`) or HTTP `503` without inventing placeholder food items.
