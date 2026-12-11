"""Tests for EcoBite OpenCV + FoodSeg103 YOLO food recognition and AI-assisted draft flow."""

from __future__ import annotations

import json
import sys
import uuid
from collections.abc import Generator
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import anyio
import cv2
import numpy as np
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai import food_detector  # noqa: E402
from app.core.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402

SAMPLES_DIR = BACKEND_DIR / "tests" / "fixtures" / "food_samples"


@dataclass
class SimpleResponse:
    status_code: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))


class ASGITestClient:
    """Minimal synchronous ASGI client supporting JSON and multipart uploads."""

    def __init__(self, asgi_app) -> None:
        self.app = asgi_app

    def request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        multipart_file: tuple[str, bytes, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> SimpleResponse:
        raw_headers: list[tuple[bytes, bytes]] = []
        body_bytes = b""

        if json_body is not None:
            body_bytes = json.dumps(json_body).encode("utf-8")
            raw_headers.append((b"content-type", b"application/json"))
            raw_headers.append((b"content-length", str(len(body_bytes)).encode("ascii")))
        elif multipart_file is not None:
            filename, file_bytes, content_type = multipart_file
            boundary = f"----EcoBiteAITest{uuid.uuid4().hex}"
            body_bytes = (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
                f"Content-Type: {content_type}\r\n\r\n"
            ).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
            raw_headers.append(
                (b"content-type", f"multipart/form-data; boundary={boundary}".encode("ascii"))
            )
            raw_headers.append((b"content-length", str(len(body_bytes)).encode("ascii")))

        if headers:
            for k, v in headers.items():
                raw_headers.append((k.lower().encode("latin-1"), v.encode("latin-1")))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": b"",
            "headers": raw_headers,
            "client": ("127.0.0.1", 50000),
            "server": ("testserver", 80),
        }

        async def _call() -> SimpleResponse:
            sent_body = False
            status_code = 500
            response_headers: dict[str, str] = {}
            chunks: list[bytes] = []

            async def receive() -> dict[str, Any]:
                nonlocal sent_body
                if not sent_body:
                    sent_body = True
                    return {"type": "http.request", "body": body_bytes, "more_body": False}
                return {"type": "http.disconnect"}

            async def send(message: dict[str, Any]) -> None:
                nonlocal status_code, response_headers
                if message["type"] == "http.response.start":
                    status_code = message["status"]
                    response_headers = {
                        k.decode("latin-1"): v.decode("latin-1")
                        for k, v in message.get("headers", [])
                    }
                elif message["type"] == "http.response.body":
                    chunks.append(message.get("body", b""))

            await self.app(scope, receive, send)
            return SimpleResponse(
                status_code=status_code,
                headers=response_headers,
                body=b"".join(chunks),
            )

        return anyio.run(_call)

    def post(
        self,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        multipart_file: tuple[str, bytes, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> SimpleResponse:
        return self.request("POST", path, json_body=json, multipart_file=multipart_file, headers=headers)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[ASGITestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield ASGITestClient(app)
    finally:
        app.dependency_overrides.clear()


def _register_producer(client: ASGITestClient) -> str:
    res = client.post(
        "/api/v1/auth/register/producer",
        json={
            "name": "AI Baker",
            "email": "aibaker@ecobite.example",
            "password": "ProducerPass1",
            "phone": "+91 9876543210",
            "business_name": "AI Test Bakery",
            "business_type": "bakery",
            "address": "Indiranagar, Bengaluru",
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def _register_consumer(client: ASGITestClient) -> str:
    res = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Consumer User",
            "email": "aiconsumer@ecobite.example",
            "password": "ConsumerPass1",
            "phone": "+91 9123456789",
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def test_model_label_verification_rejects_generic_coco():
    fake_coco_names = {0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", **{i: f"cls{i}" for i in range(4, 80)}}
    fake_session = SimpleNamespace(
        get_modelmeta=lambda: SimpleNamespace(
            custom_metadata_map={"names": repr(fake_coco_names)}
        ),
        get_outputs=lambda: [SimpleNamespace(shape=[1, 84, 8400])],
    )
    with pytest.raises(food_detector.ModelUnavailableError, match="generic non-food COCO"):
        food_detector.verify_model_labels(fake_session)  # type: ignore[arg-type]

    real_detector = food_detector.get_food_detector()
    assert len(real_detector.class_names) == 104
    assert real_detector.class_names[0] == "background"
    assert real_detector.class_names[25] == "apple"
    assert real_detector.class_names[29] == "banana"
    assert real_detector.class_names[58] == "bread"


def test_real_food_images_detection_and_annotated_preview(client: ASGITestClient):
    token = _register_producer(client)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Banana image -> single high-confidence fruit detection
    banana_bytes = (SAMPLES_DIR / "banana_fruit.jpg").read_bytes()
    banana_res = client.post(
        "/api/ai/analyze-food",
        multipart_file=("banana_fruit.jpg", banana_bytes, "image/jpeg"),
        headers=headers,
    )
    assert banana_res.status_code == 200
    banana_data = banana_res.json()
    assert banana_data["success"] is True
    assert any(d["food_name"] == "Banana" and d["category"] == "Fruits" for d in banana_data["detections"])
    assert banana_data["detections"][0]["confidence"] >= 0.80
    assert "/uploads/food_images/ai_annotated/" in banana_data["image_url"]

    # Confirm annotated file exists on disk and decodes cleanly with OpenCV
    annotated_rel = banana_data["image_url"].split("/uploads/", 1)[1]
    annotated_path = BACKEND_DIR / "uploads" / annotated_rel
    assert annotated_path.exists()
    decoded_preview = cv2.imread(str(annotated_path))
    assert decoded_preview is not None and decoded_preview.size > 0

    # 2. Mixed vegetables -> multiple detections
    veg_bytes = (SAMPLES_DIR / "vegetables.jpg").read_bytes()
    veg_res = client.post(
        "/api/ai/analyze-food",
        multipart_file=("vegetables.jpg", veg_bytes, "image/jpeg"),
        headers=headers,
    )
    assert veg_res.status_code == 200
    veg_data = veg_res.json()
    assert len(veg_data["detections"]) >= 3
    veg_names = {d["food_name"] for d in veg_data["detections"]}
    assert any(name in veg_names for name in ("Carrot", "Cucumber", "Tomato", "White Radish"))

    # 3. Bread / bakery photo -> detects Bread
    bread_bytes = (SAMPLES_DIR / "bread_bakery.jpg").read_bytes()
    bread_res = client.post(
        "/api/v1/ai/analyze-food",
        multipart_file=("bread_bakery.jpg", bread_bytes, "image/jpeg"),
        headers=headers,
    )
    assert bread_res.status_code == 200
    assert any(d["food_name"] == "Bread" and d["category"] == "Bakery products" for d in bread_res.json()["detections"])

    # 4. Pizza photo -> detects Pizza
    pizza_bytes = (SAMPLES_DIR / "pizza_meal.jpg").read_bytes()
    pizza_res = client.post(
        "/api/ai/analyze-food",
        multipart_file=("pizza_meal.jpg", pizza_bytes, "image/jpeg"),
        headers=headers,
    )
    assert pizza_res.status_code == 200
    assert any(d["food_name"] == "Pizza" and d["category"] == "Cooked meals" for d in pizza_res.json()["detections"])


def test_ai_endpoint_auth_validation_and_no_invented_results(
    client: ASGITestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    # Unauthenticated -> 401
    banana_bytes = (SAMPLES_DIR / "banana_fruit.jpg").read_bytes()
    assert (
        client.post(
            "/api/ai/analyze-food",
            multipart_file=("banana.jpg", banana_bytes, "image/jpeg"),
        ).status_code
        == 401
    )

    # Consumer role -> 403
    c_token = _register_consumer(client)
    assert (
        client.post(
            "/api/ai/analyze-food",
            multipart_file=("banana.jpg", banana_bytes, "image/jpeg"),
            headers={"Authorization": f"Bearer {c_token}"},
        ).status_code
        == 403
    )

    p_token = _register_producer(client)
    headers = {"Authorization": f"Bearer {p_token}"}

    # Unsupported file type -> 400
    assert (
        client.post(
            "/api/ai/analyze-food",
            multipart_file=("doc.txt", b"hello", "text/plain"),
            headers=headers,
        ).status_code
        == 400
    )

    # Corrupt image bytes -> 400
    assert (
        client.post(
            "/api/ai/analyze-food",
            multipart_file=("broken.jpg", b"not-a-valid-jpeg", "image/jpeg"),
            headers=headers,
        ).status_code
        == 400
    )

    # Oversized (> 5 MB) -> 400
    oversized = b"\xff\xd8\xff" + (b"0" * (5 * 1024 * 1024 + 64))
    assert (
        client.post(
            "/api/ai/analyze-food",
            multipart_file=("huge.jpg", oversized, "image/jpeg"),
            headers=headers,
        ).status_code
        == 400
    )

    # Blank white non-food image -> returns empty detections, NEVER invents results
    blank_img = np.full((320, 320, 3), 255, dtype=np.uint8)
    ok, encoded_blank = cv2.imencode(".jpg", blank_img)
    assert ok
    blank_res = client.post(
        "/api/ai/analyze-food",
        multipart_file=("blank.jpg", encoded_blank.tobytes(), "image/jpeg"),
        headers=headers,
    )
    assert blank_res.status_code == 200
    assert blank_res.json()["detections"] == []
    assert blank_res.json()["suggested_draft"] is None

    # Model unavailable / failure -> 503 error, never invents fake detections
    def _fail_detector():
        raise food_detector.ModelUnavailableError("Weights missing for test")

    monkeypatch.setattr("app.services.ai_service.get_food_detector", _fail_detector)
    fail_res = client.post(
        "/api/ai/analyze-food",
        multipart_file=("banana.jpg", banana_bytes, "image/jpeg"),
        headers=headers,
    )
    assert fail_res.status_code == 503


def test_ai_analyze_to_corrected_draft_to_producer_approval_flow(client: ASGITestClient):
    p_token = _register_producer(client)
    headers = {"Authorization": f"Bearer {p_token}"}

    bread_bytes = (SAMPLES_DIR / "bread_bakery.jpg").read_bytes()
    ai_res = client.post(
        "/api/ai/analyze-food",
        multipart_file=("bread_bakery.jpg", bread_bytes, "image/jpeg"),
        headers=headers,
    )
    assert ai_res.status_code == 200
    ai_data = ai_res.json()

    now = datetime.now(timezone.utc)
    # Producer corrects food_name/category and completes pricing, quantity, expiry, pickup -> saved as draft
    draft_res = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Artisan Sourdough & Croissant Box",
            "category": "bakery",
            "description": "Fresh baked goods reviewed by baker after AI detection.",
            "image_url": ai_data["original_image_url"],
            "original_price": "350.00",
            "discounted_price": "160.00",
            "available_quantity": "4",
            "quantity_unit": "box",
            "pickup_start": (now + timedelta(hours=1)).isoformat(),
            "pickup_end": (now + timedelta(hours=3)).isoformat(),
            "expiry_datetime": (now + timedelta(hours=6)).isoformat(),
            "status": "draft",
        },
        headers=headers,
    )
    assert draft_res.status_code == 201
    draft_id = draft_res.json()["id"]
    assert draft_res.json()["status"] == "draft"

    # Producer explicitly approves draft before publishing
    approve_res = client.post(
        f"/api/v1/producer/listings/{draft_id}/approve",
        headers=headers,
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "active"


def test_gemini_vision_suggests_exact_dish_name_and_rejects_non_food(
    client: ASGITestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    from app.services import ai_service

    token = _register_producer(client)
    headers = {"Authorization": f"Bearer {token}"}
    sample_bytes = (SAMPLES_DIR / "pizza_meal.jpg").read_bytes()

    monkeypatch.setattr(ai_service.settings, "GEMINI_API_KEY", "test-gemini-key")

    class _FakeHttpResp:
        def __init__(self, payload: dict[str, Any]) -> None:
            self._body = json.dumps(payload).encode("utf-8")

        def read(self) -> bytes:
            return self._body

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

    # 1. Gemini identifies exact dish name
    monkeypatch.setattr(
        ai_service,
        "urlopen",
        lambda *_args, **_kwargs: _FakeHttpResp(
            {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {
                                            "is_edible_food": True,
                                            "food_name": "Chicken Biryani",
                                            "category": "cooked_meals",
                                            "description": "Spiced basmati rice cooked with chicken pieces.",
                                        }
                                    )
                                }
                            ]
                        }
                    }
                ]
            }
        ),
    )

    res = client.post(
        "/api/ai/analyze-food",
        multipart_file=("biryani.jpg", sample_bytes, "image/jpeg"),
        headers=headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["suggested_draft"]["food_name"] == "Chicken Biryani"
    assert data["suggested_draft"]["category"] == "cooked_meals"
    assert "Chicken Biryani" in data["message"]

    # 2. Gemini rejects non-food image
    monkeypatch.setattr(
        ai_service,
        "urlopen",
        lambda *_args, **_kwargs: _FakeHttpResp(
            {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {
                                            "is_edible_food": False,
                                            "food_name": "",
                                            "category": "other",
                                            "description": "",
                                        }
                                    )
                                }
                            ]
                        }
                    }
                ]
            }
        ),
    )

    non_food_res = client.post(
        "/api/ai/analyze-food",
        multipart_file=("receipt.jpg", sample_bytes, "image/jpeg"),
        headers=headers,
    )
    assert non_food_res.status_code == 200
    non_food_data = non_food_res.json()
    assert non_food_data["detections"] == []
    assert non_food_data["suggested_draft"] is None
    assert "No edible food items detected" in non_food_data["message"]
