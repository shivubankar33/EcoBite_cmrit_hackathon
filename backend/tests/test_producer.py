"""End-to-end tests for EcoBite Producer Dashboard, food listings, cloud upload, AI drafts, pickup verification, and analytics."""

from __future__ import annotations

import hashlib
import json
import secrets
import sys
import uuid
from collections.abc import Generator
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import anyio
import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base, CarbonImpactRecord, FoodListing, Payment, PickupToken  # noqa: E402
from app.services import storage_service  # noqa: E402
from app.services.reservation_service import create_reservation_atomic  # noqa: E402


@dataclass
class SimpleResponse:
    status_code: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))


class ASGITestClient:
    """Minimal synchronous ASGI client supporting JSON and multipart file uploads."""

    def __init__(self, asgi_app) -> None:
        self.app = asgi_app

    def request(
        self,
        method: str,
        path_with_query: str,
        *,
        json_body: dict[str, Any] | None = None,
        multipart_file: tuple[str, bytes, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> SimpleResponse:
        if "?" in path_with_query:
            path, query_str = path_with_query.split("?", 1)
        else:
            path, query_str = path_with_query, ""

        raw_headers: list[tuple[bytes, bytes]] = []
        body_bytes = b""

        if json_body is not None:
            body_bytes = json.dumps(json_body).encode("utf-8")
            raw_headers.append((b"content-type", b"application/json"))
            raw_headers.append((b"content-length", str(len(body_bytes)).encode("ascii")))
        elif multipart_file is not None:
            filename, file_bytes, content_type = multipart_file
            boundary = f"----EcoBiteTestBoundary{uuid.uuid4().hex}"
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
            "query_string": query_str.encode("ascii"),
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

    def get(self, path: str, *, headers: dict[str, str] | None = None) -> SimpleResponse:
        return self.request("GET", path, headers=headers)

    def post(
        self,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        multipart_file: tuple[str, bytes, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> SimpleResponse:
        return self.request(
            "POST",
            path,
            json_body=json,
            multipart_file=multipart_file,
            headers=headers,
        )

    def patch(
        self,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> SimpleResponse:
        return self.request("PATCH", path, json_body=json, headers=headers)

    def delete(self, path: str, *, headers: dict[str, str] | None = None) -> SimpleResponse:
        return self.request("DELETE", path, headers=headers)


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


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_producer(client: ASGITestClient, email: str = "baker@ecobite.example") -> dict[str, Any]:
    res = client.post(
        "/api/v1/auth/register/producer",
        json={
            "name": "Hearth Owner",
            "email": email,
            "password": "ProducerPass1",
            "phone": "+91 9876543210",
            "business_name": "Hearth & Grain Bakery",
            "business_type": "bakery",
            "address": "100 Feet Road, Indiranagar, Bengaluru",
        },
    )
    assert res.status_code == 201
    return res.json()


def _register_consumer(client: ASGITestClient, email: str = "buyer@ecobite.example") -> dict[str, Any]:
    res = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Maya Buyer",
            "email": email,
            "password": "ConsumerPass1",
            "phone": "+91 9123456789",
        },
    )
    assert res.status_code == 201
    return res.json()


def _future_windows() -> dict[str, str]:
    now = datetime.now(timezone.utc)
    return {
        "pickup_start": (now + timedelta(hours=1)).isoformat(),
        "pickup_end": (now + timedelta(hours=3)).isoformat(),
        "expiry_datetime": (now + timedelta(hours=6)).isoformat(),
    }


def test_producer_image_upload_and_cloud_storage_url_persistence(
    client: ASGITestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
):
    producer = _register_producer(client)
    token = producer["access_token"]

    # Reject non-image files
    bad_upload = client.post(
        "/api/v1/producer/uploads/image",
        multipart_file=("notes.txt", b"not-an-image", "text/plain"),
        headers=_auth(token),
    )
    assert bad_upload.status_code == 400

    # Cloud storage mock (Cloudinary) verifies cloud URL is returned and stored in DB
    monkeypatch.setattr(storage_service.settings, "STORAGE_BACKEND", "cloudinary")
    monkeypatch.setattr(storage_service.settings, "CLOUDINARY_CLOUD_NAME", "ecobite-cloud")
    monkeypatch.setattr(storage_service.settings, "CLOUDINARY_API_KEY", "test-key")
    monkeypatch.setattr(storage_service.settings, "CLOUDINARY_API_SECRET", "test-secret")
    monkeypatch.setattr(
        storage_service,
        "_upload_to_cloudinary",
        lambda _data, fname, _ct: f"https://res.cloudinary.com/ecobite-cloud/image/upload/v1/{fname}",
    )

    cloud_upload = client.post(
        "/api/v1/producer/uploads/image",
        multipart_file=("croissant.jpg", b"\xff\xd8\xff\xe0fake-jpeg-bytes", "image/jpeg"),
        headers=_auth(token),
    )
    assert cloud_upload.status_code == 201
    cloud_data = cloud_upload.json()
    assert cloud_data["storage_backend"] == "cloudinary"
    assert cloud_data["image_url"].startswith("https://res.cloudinary.com/ecobite-cloud/")

    # Create listing with uploaded cloud image URL
    windows = _future_windows()
    windows["pickup_start"] = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    create_res = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Artisan Croissant Box",
            "category": "bakery",
            "description": "Fresh butter croissants baked this morning.",
            "image_url": cloud_data["image_url"],
            "original_price": "320.00",
            "discounted_price": "149.00",
            "available_quantity": "4",
            "quantity_unit": "box",
            **windows,
        },
        headers=_auth(token),
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["image_url"] == cloud_data["image_url"]

    db_listing = db_session.scalar(select(FoodListing).where(FoodListing.id == created["id"]))
    assert db_listing is not None
    assert db_listing.image_url == cloud_data["image_url"]


@pytest.mark.parametrize(
    "category",
    ["bakery", "fruits", "vegetables", "cooked_meals", "dairy", "grocery", "other"],
)
def test_all_seven_food_categories_supported(client: ASGITestClient, category: str):
    producer = _register_producer(client, email=f"cat-{category}@ecobite.example")
    windows = _future_windows()
    res = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": f"Surplus {category}",
            "category": category,
            "original_price": "200.00",
            "discounted_price": "99.00",
            "available_quantity": "3",
            "quantity_unit": "pack",
            **windows,
        },
        headers=_auth(producer["access_token"]),
    )
    assert res.status_code == 201
    assert res.json()["category"] == category


def test_listing_validation_prevents_negative_values_and_expired_publish(client: ASGITestClient):
    producer = _register_producer(client)
    token = producer["access_token"]
    windows = _future_windows()

    # Negative original price
    assert (
        client.post(
            "/api/v1/producer/listings",
            json={
                "food_name": "Bad Price",
                "category": "bakery",
                "original_price": "-10.00",
                "discounted_price": "5.00",
                "available_quantity": "2",
                "quantity_unit": "box",
                **windows,
            },
            headers=_auth(token),
        ).status_code
        == 422
    )

    # Negative quantity
    assert (
        client.post(
            "/api/v1/producer/listings",
            json={
                "food_name": "Bad Qty",
                "category": "bakery",
                "original_price": "100.00",
                "discounted_price": "50.00",
                "available_quantity": "-1",
                "quantity_unit": "box",
                **windows,
            },
            headers=_auth(token),
        ).status_code
        == 422
    )

    # Discounted price > original price
    assert (
        client.post(
            "/api/v1/producer/listings",
            json={
                "food_name": "Bad Discount",
                "category": "bakery",
                "original_price": "100.00",
                "discounted_price": "150.00",
                "available_quantity": "2",
                "quantity_unit": "box",
                **windows,
            },
            headers=_auth(token),
        ).status_code
        == 422
    )

    # Publishing an expired listing rejected
    past = datetime.now(timezone.utc) - timedelta(hours=2)
    expired_res = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Expired Loaf",
            "category": "bakery",
            "original_price": "100.00",
            "discounted_price": "40.00",
            "available_quantity": "2",
            "quantity_unit": "box",
            "pickup_start": (past - timedelta(hours=3)).isoformat(),
            "pickup_end": (past - timedelta(hours=1)).isoformat(),
            "expiry_datetime": past.isoformat(),
            "status": "active",
        },
        headers=_auth(token),
    )
    assert expired_res.status_code == 422
    assert "expired" in json.dumps(expired_res.json()["detail"]).lower()


def test_edit_delete_status_buckets_and_ai_draft_approval(
    client: ASGITestClient,
    db_session: Session,
):
    producer = _register_producer(client)
    other_producer = _register_producer(client, email="other@ecobite.example")
    token = producer["access_token"]
    windows = _future_windows()

    # 1. Create an active listing and edit it
    active_res = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Sourdough Pack",
            "category": "bakery",
            "original_price": "300.00",
            "discounted_price": "150.00",
            "available_quantity": "5",
            "quantity_unit": "box",
            **windows,
        },
        headers=_auth(token),
    )
    assert active_res.status_code == 201
    listing_id = active_res.json()["id"]

    # Another producer cannot edit or delete it
    assert (
        client.patch(
            f"/api/v1/producer/listings/{listing_id}",
            json={"food_name": "Hijacked"},
            headers=_auth(other_producer["access_token"]),
        ).status_code
        == 404
    )

    edit_res = client.patch(
        f"/api/v1/producer/listings/{listing_id}",
        json={"food_name": "Organic Sourdough Pack", "available_quantity": "6"},
        headers=_auth(token),
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["food_name"] == "Organic Sourdough Pack"
    assert Decimal(edit_res.json()["available_quantity"]) == Decimal("6.00")

    # 2. Create AI draft and approve it
    draft_res = client.post(
        "/api/v1/producer/listings/ai-draft",
        json={"image_url": "https://cdn.example.com/fresh-croissant.jpg"},
        headers=_auth(token),
    )
    assert draft_res.status_code == 201
    draft_data = draft_res.json()
    assert draft_data["status"] == "draft"
    assert draft_data["category"] == "bakery"

    approve_res = client.post(
        f"/api/v1/producer/listings/{draft_data['id']}/approve",
        headers=_auth(token),
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "active"

    # 3. Expired AI draft cannot be approved
    past_draft = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Stale Draft",
            "category": "other",
            "original_price": "100.00",
            "discounted_price": "50.00",
            "available_quantity": "2",
            "quantity_unit": "box",
            "pickup_start": (datetime.now(timezone.utc) - timedelta(hours=5)).isoformat(),
            "pickup_end": (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat(),
            "expiry_datetime": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat(),
            "status": "draft",
        },
        headers=_auth(token),
    )
    assert past_draft.status_code == 201
    assert (
        client.post(
            f"/api/v1/producer/listings/{past_draft.json()['id']}/approve",
            headers=_auth(token),
        ).status_code
        == 422
    )

    # Delete unreserved draft succeeds
    del_res = client.delete(
        f"/api/v1/producer/listings/{past_draft.json()['id']}",
        headers=_auth(token),
    )
    assert del_res.status_code == 200

    # 4. Create an expired active-in-DB record and verify automatic expiration transition
    expired_row = FoodListing(
        producer_id=producer["user"]["producer_profile"]["id"],
        food_name="Yesterday Salad",
        category="vegetables",
        original_price=Decimal("200.00"),
        discounted_price=Decimal("80.00"),
        available_quantity=Decimal("2.00"),
        reserved_quantity=Decimal("0.00"),
        quantity_unit="pack",
        pickup_start=datetime.now(timezone.utc) - timedelta(hours=6),
        pickup_end=datetime.now(timezone.utc) - timedelta(hours=3),
        expiry_datetime=datetime.now(timezone.utc) - timedelta(hours=1),
        status="active",
    )
    db_session.add(expired_row)
    db_session.commit()

    expired_filter = client.get("/api/v1/producer/listings?status_filter=expired", headers=_auth(token))
    assert expired_filter.status_code == 200
    assert any(item["food_name"] == "Yesterday Salad" for item in expired_filter.json()["listings"])


def test_full_reservation_notifications_pickup_verification_and_analytics(
    client: ASGITestClient,
    db_session: Session,
):
    producer = _register_producer(client)
    consumer = _register_consumer(client)
    p_token = producer["access_token"]
    c_token = consumer["access_token"]
    windows = _future_windows()

    # Consumer cannot access producer endpoints
    assert client.get("/api/v1/producer/listings", headers=_auth(c_token)).status_code == 403

    # Producer creates listing with 2 boxes
    listing = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Evening Pastry Deal",
            "category": "bakery",
            "original_price": "400.00",
            "discounted_price": "180.00",
            "available_quantity": "2",
            "quantity_unit": "box",
            "unit_weight_kg": "0.5000",
            "carbon_factor_key": "wheat_rye",
            **windows,
        },
        headers=_auth(p_token),
    ).json()

    # Consumer reserves all 2 boxes atomically -> listing becomes sold_out and producer gets notification
    reservation = create_reservation_atomic(
        db_session,
        consumer_id=consumer["user"]["consumer_profile"]["id"],
        listing_id=listing["id"],
        quantity=2,
    )
    reservation.reservation_status = "confirmed"
    raw_pickup_code = secrets.token_urlsafe(32)
    db_session.add(
        Payment(
            reservation_id=reservation.id,
            gateway_order_id="order_test_001",
            gateway_payment_id="pay_test_001",
            amount=reservation.total_amount,
            payment_status="captured",
        )
    )
    db_session.add(
        PickupToken(
            reservation_id=reservation.id,
            token_hash=hashlib.sha256(raw_pickup_code.encode("utf-8")).hexdigest(),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=3),
            status="active",
        )
    )
    db_session.commit()
    stored_token = db_session.scalar(
        select(PickupToken).where(PickupToken.reservation_id == reservation.id)
    )
    assert stored_token is not None
    assert stored_token.token_hash == hashlib.sha256(raw_pickup_code.encode("utf-8")).hexdigest()
    assert stored_token.token_hash != raw_pickup_code

    # Sold-out & reserved filters both reflect the reservation
    sold_out = client.get("/api/v1/producer/listings?status_filter=sold_out", headers=_auth(p_token)).json()
    reserved = client.get("/api/v1/producer/listings?status_filter=reserved", headers=_auth(p_token)).json()
    assert len(sold_out["listings"]) == 1
    assert len(reserved["listings"]) == 1

    # Deleting a listing with reservations returns 409 Conflict cleanly
    assert (
        client.delete(f"/api/v1/producer/listings/{listing['id']}", headers=_auth(p_token)).status_code
        == 409
    )

    # Producer receives reservation notification and can mark it read
    notifs = client.get("/api/v1/producer/notifications", headers=_auth(p_token)).json()
    assert len(notifs) >= 1
    assert "Evening Pastry Deal" in notifs[0]["message"]
    assert notifs[0]["read_status"] is False

    read_res = client.patch(
        f"/api/v1/producer/notifications/{notifs[0]['id']}/read",
        headers=_auth(p_token),
    )
    assert read_res.status_code == 200
    assert read_res.json()["read_status"] is True

    # Producer lists reservations
    res_list = client.get("/api/v1/producer/reservations", headers=_auth(p_token)).json()
    assert len(res_list) == 1
    assert res_list[0]["consumer_name"] == "Maya Buyer"
    assert res_list[0]["reservation_status"] == "confirmed"

    # Invalid tokens and unauthorized roles cannot redeem a pickup.
    invalid_verify = client.post(
        "/api/pickup/verify",
        json={"token": secrets.token_urlsafe(32)},
        headers=_auth(p_token),
    )
    assert invalid_verify.status_code == 404
    assert client.post(
        "/api/pickup/verify",
        json={"token": raw_pickup_code},
    ).status_code == 401
    assert client.post(
        "/api/pickup/verify",
        json={"token": raw_pickup_code},
        headers=_auth(c_token),
    ).status_code == 403

    # Enforce the configured pickup window and ticket expiry.
    listing_row = db_session.get(FoodListing, listing["id"])
    assert listing_row is not None
    listing_row.pickup_start = datetime.now(timezone.utc) + timedelta(hours=1)
    db_session.commit()
    early_verify = client.post(
        "/api/pickup/verify",
        json={"token": raw_pickup_code},
        headers=_auth(p_token),
    )
    assert early_verify.status_code == 400
    assert "not started" in early_verify.json()["detail"]

    listing_row.pickup_start = datetime.now(timezone.utc) - timedelta(minutes=5)
    stored_token.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()
    expired_verify = client.post(
        "/api/pickup/verify",
        json={"token": raw_pickup_code},
        headers=_auth(p_token),
    )
    assert expired_verify.status_code == 400
    assert "expired" in expired_verify.json()["detail"]
    stored_token.status = "active"
    stored_token.expires_at = datetime.now(timezone.utc) + timedelta(hours=3)
    db_session.commit()

    # Producer verifies pickup using the secure one-time token.
    verify_res = client.post(
        "/api/pickup/verify",
        json={"token": raw_pickup_code},
        headers=_auth(p_token),
    )
    assert verify_res.status_code == 200
    verified = verify_res.json()
    assert verified["reservation_id"] == reservation.id
    assert verified["reservation_status"] == "redeemed"
    assert Decimal(str(verified["total_amount"])) == Decimal("360.00")
    assert Decimal(str(verified["estimated_co2e_kg"])) == Decimal("1.5700")

    producer_impact_before_duplicate = client.get(
        "/api/v1/producer/analytics",
        headers=_auth(p_token),
    ).json()
    consumer_impact_before_duplicate = client.get(
        "/api/v1/consumer/carbon-impact",
        headers=_auth(c_token),
    ).json()
    assert producer_impact_before_duplicate["redeemed_orders"] == 1
    assert producer_impact_before_duplicate["impact_estimate_count"] == 1
    assert Decimal(
        str(producer_impact_before_duplicate["total_co2e_avoided_kg"])
    ) == Decimal("1.5700")
    assert consumer_impact_before_duplicate["completed_pickups"] == 1
    assert consumer_impact_before_duplicate["impact_estimate_count"] == 1
    assert Decimal(
        str(consumer_impact_before_duplicate["total_co2e_saved_kg"])
    ) == Decimal("1.57")

    # Duplicate pickup verification rejected with 409
    dup_verify = client.post(
        "/api/pickup/verify",
        json={"token": raw_pickup_code},
        headers=_auth(p_token),
    )
    assert dup_verify.status_code == 409
    assert stored_token.status == "redeemed"
    assert stored_token.redeemed_at is not None
    assert stored_token.reservation.reservation_status == "redeemed"
    assert stored_token.reservation.listing.reserved_quantity == Decimal("0.00")
    assert db_session.scalar(select(func.count(CarbonImpactRecord.id))) == 1

    producer_impact_after_duplicate = client.get(
        "/api/v1/producer/analytics",
        headers=_auth(p_token),
    ).json()
    consumer_impact_after_duplicate = client.get(
        "/api/v1/consumer/carbon-impact",
        headers=_auth(c_token),
    ).json()
    assert producer_impact_after_duplicate["redeemed_orders"] == (
        producer_impact_before_duplicate["redeemed_orders"]
    )
    assert producer_impact_after_duplicate["impact_estimate_count"] == (
        producer_impact_before_duplicate["impact_estimate_count"]
    )
    assert producer_impact_after_duplicate["total_co2e_avoided_kg"] == (
        producer_impact_before_duplicate["total_co2e_avoided_kg"]
    )
    assert producer_impact_after_duplicate["monthly_impact"] == (
        producer_impact_before_duplicate["monthly_impact"]
    )
    assert consumer_impact_after_duplicate["completed_pickups"] == (
        consumer_impact_before_duplicate["completed_pickups"]
    )
    assert consumer_impact_after_duplicate["impact_estimate_count"] == (
        consumer_impact_before_duplicate["impact_estimate_count"]
    )
    assert consumer_impact_after_duplicate["total_co2e_saved_kg"] == (
        consumer_impact_before_duplicate["total_co2e_saved_kg"]
    )
    assert consumer_impact_after_duplicate["monthly_impact"] == (
        consumer_impact_before_duplicate["monthly_impact"]
    )

    # Overview & Analytics reflect real DB revenue and CO2e impact
    overview = client.get("/api/v1/producer/overview", headers=_auth(p_token)).json()
    assert overview["sold_out_listings"] == 1
    assert overview["redeemed_pickups"] == 1
    assert Decimal(str(overview["recovered_revenue"])) == Decimal("360.00")
    assert Decimal(str(overview["estimated_co2e_kg"])) == Decimal("1.5700")

    analytics = client.get("/api/v1/producer/analytics", headers=_auth(p_token)).json()
    assert Decimal(str(analytics["total_revenue"])) == Decimal("360.00")
    assert Decimal(str(analytics["redeemed_revenue"])) == Decimal("360.00")
    assert analytics["redeemed_orders"] == 1
    assert Decimal(str(analytics["total_co2e_avoided_kg"])) == Decimal("1.5700")
    assert analytics["redeemed_orders"] == 1
    assert analytics["impact_estimate_count"] == 1
