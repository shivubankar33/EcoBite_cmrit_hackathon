"""End-to-end tests for EcoBite Consumer Marketplace using a real Producer account."""

from __future__ import annotations

import json
import sys
from collections.abc import Generator
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import anyio
import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base, FoodListing, Payment  # noqa: E402
from app.services import consumer_service, recipe_service  # noqa: E402


@dataclass
class SimpleResponse:
    status_code: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))


class ASGITestClient:
    """Minimal synchronous ASGI client supporting query strings and JSON."""

    def __init__(self, asgi_app) -> None:
        self.app = asgi_app

    def request(
        self,
        method: str,
        path_with_query: str,
        *,
        json_body: dict[str, Any] | None = None,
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
        headers: dict[str, str] | None = None,
    ) -> SimpleResponse:
        return self.request("POST", path, json_body=json, headers=headers)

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


def _register_producer(
    client: ASGITestClient,
    *,
    email: str,
    business_name: str,
    lat: str = "12.978369",
    lng: str = "77.640836",
) -> dict[str, Any]:
    res = client.post(
        "/api/v1/auth/register/producer",
        json={
            "name": f"Owner of {business_name}",
            "email": email,
            "password": "ProducerPass1",
            "phone": "+91 9876543210",
            "business_name": business_name,
            "business_type": "bakery",
            "address": "100 Feet Road, Indiranagar, Bengaluru",
            "latitude": lat,
            "longitude": lng,
        },
    )
    assert res.status_code == 201
    return res.json()


def _register_consumer(client: ASGITestClient, email: str = "consumer1@ecobite.example") -> dict[str, Any]:
    res = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Aarav Consumer",
            "email": email,
            "password": "ConsumerPass1",
            "phone": "+91 9123456789",
        },
    )
    assert res.status_code == 201
    return res.json()


def test_documented_carbon_factor_catalog_is_public(client: ASGITestClient):
    response = client.get("/api/v1/carbon/factors")

    assert response.status_code == 200
    catalog = response.json()
    assert catalog["source_url"] == "https://ourworldindata.org/grapher/ghg-per-kg-poore"
    assert any(
        factor["key"] == "apples" and factor["factor_kg_co2e_per_kg"] == "0.43"
        for factor in catalog["factors"]
    )


def test_consumer_only_sees_valid_available_listings_and_filters_accurately(
    client: ASGITestClient,
    db_session: Session,
):
    # Actual producer accounts create real DB listings
    near_producer = _register_producer(
        client,
        email="near.bakery@ecobite.example",
        business_name="Indiranagar Hearth",
        lat="12.978369",
        lng="77.640836",
    )
    far_producer = _register_producer(
        client,
        email="far.cafe@ecobite.example",
        business_name="Whitefield Bistro",
        lat="12.969800",
        lng="77.750000",
    )
    consumer = _register_consumer(client)
    c_token = consumer["access_token"]
    p1_token = near_producer["access_token"]
    p2_token = far_producer["access_token"]

    now = datetime.now(timezone.utc)

    # 1. Active listing ready for pickup NOW (high discount, near)
    l1 = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Sourdough Pastry Box",
            "category": "bakery",
            "description": "Croissants and sourdough",
            "original_price": "400.00",
            "discounted_price": "150.00",
            "available_quantity": "4",
            "quantity_unit": "box",
            "pickup_start": (now - timedelta(minutes=15)).isoformat(),
            "pickup_end": (now + timedelta(hours=2)).isoformat(),
            "expiry_datetime": (now + timedelta(hours=5)).isoformat(),
            "status": "active",
        },
        headers=_auth(p1_token),
    )
    assert l1.status_code == 201

    # 2. Active listing upcoming later today (lower discount, far)
    l2 = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Organic Veggie Basket",
            "category": "vegetables",
            "original_price": "200.00",
            "discounted_price": "140.00",
            "available_quantity": "3",
            "quantity_unit": "pack",
            "pickup_start": (now + timedelta(hours=2)).isoformat(),
            "pickup_end": (now + timedelta(hours=4)).isoformat(),
            "expiry_datetime": (now + timedelta(hours=6)).isoformat(),
            "status": "active",
        },
        headers=_auth(p2_token),
    )
    assert l2.status_code == 201

    # 3. Draft listing (must NOT appear to consumers)
    draft_res = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Hidden Draft Cake",
            "category": "bakery",
            "original_price": "300.00",
            "discounted_price": "100.00",
            "available_quantity": "2",
            "quantity_unit": "box",
            "pickup_start": (now + timedelta(hours=1)).isoformat(),
            "pickup_end": (now + timedelta(hours=2)).isoformat(),
            "expiry_datetime": (now + timedelta(hours=4)).isoformat(),
            "status": "draft",
        },
        headers=_auth(p1_token),
    )
    assert draft_res.status_code == 201

    # 4. Expired listing inserted directly in DB (must NOT appear to consumers)
    db_session.add(
        FoodListing(
            producer_id=near_producer["user"]["producer_profile"]["id"],
            food_name="Expired Morning Muffins",
            category="bakery",
            original_price=Decimal("200.00"),
            discounted_price=Decimal("80.00"),
            available_quantity=Decimal("2.00"),
            reserved_quantity=Decimal("0.00"),
            quantity_unit="box",
            pickup_start=now - timedelta(hours=5),
            pickup_end=now - timedelta(hours=2),
            expiry_datetime=now - timedelta(hours=1),
            status="active",
        )
    )
    db_session.commit()

    # Consumer Home returns only the 2 valid active listings
    home = client.get("/api/v1/consumer/home?lat=12.9716&lng=77.6412", headers=_auth(c_token))
    assert home.status_code == 200
    home_data = home.json()
    names = {item["food_name"] for item in home_data["latest_listings"]}
    assert names == {"Sourdough Pastry Box", "Organic Veggie Basket"}

    # Search by food name
    search_res = client.get("/api/v1/consumer/listings?q=Sourdough", headers=_auth(c_token)).json()
    assert search_res["total"] == 1
    assert search_res["listings"][0]["food_name"] == "Sourdough Pastry Box"

    # Filter by category
    veg_res = client.get("/api/v1/consumer/listings?category=vegetables", headers=_auth(c_token)).json()
    assert veg_res["total"] == 1
    assert veg_res["listings"][0]["food_name"] == "Organic Veggie Basket"

    # Filter by max_price and min_discount
    disc_res = client.get(
        "/api/v1/consumer/listings?min_discount=50&max_price=160",
        headers=_auth(c_token),
    ).json()
    assert disc_res["total"] == 1
    assert disc_res["listings"][0]["food_name"] == "Sourdough Pastry Box"

    # Filter by distance (Indiranagar ~0.75 km vs Whitefield ~11.8 km)
    near_res = client.get(
        "/api/v1/consumer/listings?lat=12.9716&lng=77.6412&max_distance_km=3",
        headers=_auth(c_token),
    ).json()
    assert near_res["total"] == 1
    assert near_res["listings"][0]["distance_km"] is not None
    assert near_res["listings"][0]["distance_km"] < 3.0

    # Filter by pickup availability ("now")
    now_res = client.get("/api/v1/consumer/listings?pickup_availability=now", headers=_auth(c_token)).json()
    assert now_res["total"] == 1
    assert now_res["listings"][0]["food_name"] == "Sourdough Pastry Box"

    # Category counts reflect only valid active listings
    cats = client.get("/api/v1/consumer/categories", headers=_auth(c_token)).json()
    cat_map = {c["category"]: c["active_listings_count"] for c in cats}
    assert cat_map["bakery"] == 1
    assert cat_map["vegetables"] == 1


def test_maps_nearby_endpoint_uses_real_producer_coordinates_and_distance(
    client: ASGITestClient,
):
    producer = _register_producer(
        client,
        email="maps.bakery@ecobite.example",
        business_name="Maps Bakery",
        lat="12.978369",
        lng="77.640836",
    )
    consumer = _register_consumer(client, email="maps.consumer@ecobite.example")
    now = datetime.now(timezone.utc)

    listing = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Map Marker Pastry Box",
            "category": "bakery",
            "original_price": "250.00",
            "discounted_price": "100.00",
            "available_quantity": "2",
            "quantity_unit": "box",
            "pickup_start": (now - timedelta(minutes=10)).isoformat(),
            "pickup_end": (now + timedelta(hours=2)).isoformat(),
            "expiry_datetime": (now + timedelta(hours=4)).isoformat(),
            "status": "active",
        },
        headers=_auth(producer["access_token"]),
    )
    assert listing.status_code == 201

    denied = client.get(
        "/api/maps/producers/nearby?lat=12.9716&lng=77.6412",
    )
    assert denied.status_code == 401

    response = client.get(
        "/api/maps/producers/nearby?lat=12.9716&lng=77.6412&radius_km=3",
        headers=_auth(consumer["access_token"]),
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["producers"][0]["business_name"] == "Maps Bakery"
    assert payload["producers"][0]["latitude"] == 12.978369
    assert payload["producers"][0]["longitude"] == 77.640836
    assert payload["producers"][0]["distance_km"] is not None
    assert payload["producers"][0]["distance_km"] < 3.0
    assert payload["producers"][0]["listings"][0]["food_name"] == "Map Marker Pastry Box"


def test_failed_demo_payment_is_recorded_and_releases_inventory(
    client: ASGITestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(consumer_service, "_demo_payment_succeeds", lambda: False)
    producer = _register_producer(
        client,
        email="failed.payment.producer@ecobite.example",
        business_name="Failed Payment Bakery",
    )
    consumer = _register_consumer(client, email="failed.payment.consumer@ecobite.example")
    now = datetime.now(timezone.utc)
    listing = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Demo Failure Pastry",
            "category": "bakery",
            "original_price": "200.00",
            "discounted_price": "100.00",
            "available_quantity": "2",
            "quantity_unit": "box",
            "pickup_start": (now - timedelta(minutes=10)).isoformat(),
            "pickup_end": (now + timedelta(hours=2)).isoformat(),
            "expiry_datetime": (now + timedelta(hours=4)).isoformat(),
            "status": "active",
        },
        headers=_auth(producer["access_token"]),
    ).json()

    rejected_cash = client.post(
        "/api/v1/consumer/reservations",
        json={
            "listing_id": listing["id"],
            "quantity": "1",
            "payment_method": "cash_on_pickup",
        },
        headers=_auth(consumer["access_token"]),
    )
    assert rejected_cash.status_code == 422

    response = client.post(
        "/api/v1/consumer/reservations",
        json={
            "listing_id": listing["id"],
            "quantity": "1",
            "payment_method": "upi_demo",
        },
        headers=_auth(consumer["access_token"]),
    )
    assert response.status_code == 201
    result = response.json()
    assert result["payment_status"] == "failed"
    assert result["payment_method"] == "upi_demo"
    assert result["is_demo"] is True
    assert result["transaction_id"].startswith("ECO-DEMO-")
    assert result["reservation_status"] == "cancelled"
    assert result["pickup_code"] is None

    payment = db_session.scalar(select(Payment))
    assert payment is not None
    assert payment.transaction_id == result["transaction_id"]
    assert payment.is_demo is True
    restored_listing = db_session.get(FoodListing, listing["id"])
    assert restored_listing is not None
    assert restored_listing.available_quantity == Decimal("2.00")
    assert client.post(
        f"/api/v1/consumer/tickets/{result['id']}/issue",
        headers=_auth(consumer["access_token"]),
    ).status_code == 404


def test_end_to_end_consumer_reservation_duplicate_oversell_qr_ticket_favourites_and_carbon(
    client: ASGITestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(consumer_service, "_demo_payment_succeeds", lambda: True)
    producer = _register_producer(
        client,
        email="artisan.producer@ecobite.example",
        business_name="Artisan Oven",
    )
    consumer1 = _register_consumer(client, email="c1@ecobite.example")
    consumer2 = _register_consumer(client, email="c2@ecobite.example")

    p_token = producer["access_token"]
    c1_token = consumer1["access_token"]
    c2_token = consumer2["access_token"]
    producer_id = producer["user"]["producer_profile"]["id"]

    # Producer cannot call consumer marketplace endpoints -> 403
    assert client.get("/api/v1/consumer/home", headers=_auth(p_token)).status_code == 403

    now = datetime.now(timezone.utc)
    listing = client.post(
        "/api/v1/producer/listings",
        json={
            "food_name": "Evening Croissant Bag",
            "category": "bakery",
            "description": "4 butter croissants",
            "original_price": "300.00",
            "discounted_price": "120.00",
            "available_quantity": "3",
            "quantity_unit": "box",
            "unit_weight_kg": "0.5000",
            "carbon_factor_key": "wheat_rye",
            "pickup_start": (now - timedelta(minutes=10)).isoformat(),
            "pickup_end": (now + timedelta(hours=3)).isoformat(),
            "expiry_datetime": (now + timedelta(hours=5)).isoformat(),
            "status": "active",
        },
        headers=_auth(p_token),
    ).json()
    listing_id = listing["id"]

    # Detail endpoint shows listing + producer info + CO2e estimate
    detail = client.get(f"/api/v1/consumer/listings/{listing_id}", headers=_auth(c1_token))
    assert detail.status_code == 200
    assert detail.json()["producer"]["business_name"] == "Artisan Oven"
    assert Decimal(str(detail.json()["estimated_co2e_per_unit_kg"])) == Decimal("0.7850")

    # Consumer 1 reserves 2 of 3 boxes
    reserve1 = client.post(
        "/api/v1/consumer/reservations",
        json={"listing_id": listing_id, "quantity": "2", "payment_method": "upi_demo"},
        headers=_auth(c1_token),
    )
    assert reserve1.status_code == 201
    order1 = reserve1.json()
    assert order1["reservation_status"] == "confirmed"
    assert order1["payment_status"] == "captured"
    assert order1["payment_method"] == "upi_demo"
    assert order1["is_demo"] is True
    assert order1["transaction_id"].startswith("ECO-DEMO-")
    assert Decimal(str(order1["total_amount"])) == Decimal("240.00")
    assert len(order1["pickup_code"]) >= 40

    # Prevent duplicate active reservation for the same listing by Consumer 1 -> 409
    dup_reserve = client.post(
        "/api/v1/consumer/reservations",
        json={"listing_id": listing_id, "quantity": "1", "payment_method": "card_demo"},
        headers=_auth(c1_token),
    )
    assert dup_reserve.status_code == 409

    # Prevent overselling by Consumer 2 (only 1 remaining, requesting 2) -> 409
    oversell = client.post(
        "/api/v1/consumer/reservations",
        json={"listing_id": listing_id, "quantity": "2", "payment_method": "upi_demo"},
        headers=_auth(c2_token),
    )
    assert oversell.status_code == 409

    # Consumer 2 reserves final 1 box -> listing becomes sold_out and disappears from consumer explore
    reserve2 = client.post(
        "/api/v1/consumer/reservations",
        json={"listing_id": listing_id, "quantity": "1", "payment_method": "card_demo"},
        headers=_auth(c2_token),
    )
    assert reserve2.status_code == 201
    order2 = reserve2.json()

    pending_carbon = client.get(
        "/api/v1/consumer/carbon-impact",
        headers=_auth(c1_token),
    ).json()
    assert pending_carbon["completed_pickups"] == 0
    assert Decimal(str(pending_carbon["total_co2e_saved_kg"])) == Decimal("0.00")

    explore_after = client.get("/api/v1/consumer/listings", headers=_auth(c1_token)).json()
    assert explore_after["total"] == 0

    # Consumer 1 fetches QR pickup ticket and Producer verifies it!
    ticket = client.post(
        f"/api/v1/consumer/tickets/{order1['id']}/issue",
        headers=_auth(c1_token),
    )
    assert ticket.status_code == 200
    ticket_data = ticket.json()
    assert ticket_data["pickup_code"] != order1["pickup_code"]
    assert ticket_data["qr_payload"] == ticket_data["pickup_code"]
    assert ticket_data["ticket_status"] == "active"

    # Producer redeems Consumer 1's QR pickup code
    verify_res = client.post(
        "/api/pickup/verify",
        json={"token": ticket_data["pickup_code"]},
        headers=_auth(p_token),
    )
    assert verify_res.status_code == 200

    # Ticket now reflects redeemed status
    ticket_after_response = client.post(
        f"/api/v1/consumer/tickets/{order1['id']}/issue",
        headers=_auth(c1_token),
    )
    assert ticket_after_response.status_code == 200
    ticket_after = ticket_after_response.json()
    assert ticket_after["ticket_status"] == "redeemed"
    assert ticket_after["reservation_status"] == "redeemed"
    assert ticket_after["pickup_code"] is None

    # Consumer 2 cancels their reservation -> inventory restores to 1 and listing becomes active again
    cancel_res = client.post(
        f"/api/v1/consumer/reservations/{order2['id']}/cancel",
        headers=_auth(c2_token),
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["reservation_status"] == "cancelled"

    explore_restored = client.get("/api/v1/consumer/listings", headers=_auth(c1_token)).json()
    assert explore_restored["total"] == 1
    assert Decimal(str(explore_restored["listings"][0]["available_quantity"])) == Decimal("1.00")

    # Favourites toggle & listing
    fav_add = client.post(f"/api/v1/consumer/favourites/{producer_id}", headers=_auth(c1_token))
    assert fav_add.status_code == 200
    assert fav_add.json()["is_favourited"] is True

    favs = client.get("/api/v1/consumer/favourites", headers=_auth(c1_token)).json()
    assert len(favs) == 1
    assert favs[0]["business_name"] == "Artisan Oven"
    assert favs[0]["active_listings_count"] == 1

    # Carbon savings use 1.0 kg rescued x the documented wheat/rye factor (1.57 kg CO2e/kg).
    carbon = client.get("/api/v1/consumer/carbon-impact", headers=_auth(c1_token)).json()
    assert Decimal(str(carbon["total_co2e_saved_kg"])) == Decimal("1.57")
    assert Decimal(str(carbon["redeemed_co2e_kg"])) == Decimal("1.57")
    assert carbon["completed_pickups"] == 1
    assert carbon["impact_estimate_count"] == 1
    assert carbon["history"][0]["source_quantity_unit"] == "box"
    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    month = next(item for item in carbon["monthly_impact"] if item["month"] == current_month)
    assert month["completed_pickups"] == 1
    assert Decimal(str(month["estimated_co2e_kg"])) == Decimal("1.5700")
    assert Decimal(str(carbon["total_money_saved"])) == Decimal("360.00")
    assert carbon["total_orders"] == 1


def test_recipe_suggestions_use_available_food_and_saved_recipes_are_private_and_idempotent(
    client: ASGITestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(recipe_service.settings, "GEMINI_API_KEY", "")
    producer = _register_producer(
        client,
        email="recipe.producer@ecobite.example",
        business_name="Recipe Test Kitchen",
    )
    consumer = _register_consumer(client, email="recipe.consumer@ecobite.example")
    other_consumer = _register_consumer(client, email="other.recipe.consumer@ecobite.example")
    p_token = producer["access_token"]
    c_token = consumer["access_token"]
    other_c_token = other_consumer["access_token"]
    now = datetime.now(timezone.utc)

    foods = [
        ("Wholemeal Bread Loaf", "bakery", "3", "loaf"),
        ("Banana Surplus Pack", "fruits", "4", "pack"),
        ("Seasonal Vegetable Basket", "vegetables", "2", "basket"),
    ]
    listing_ids = []
    for food_name, category, quantity, unit in foods:
        response = client.post(
            "/api/v1/producer/listings",
            json={
                "food_name": food_name,
                "category": category,
                "original_price": "200.00",
                "discounted_price": "80.00",
                "available_quantity": quantity,
                "quantity_unit": unit,
                "pickup_start": (now - timedelta(minutes=5)).isoformat(),
                "pickup_end": (now + timedelta(hours=2)).isoformat(),
                "expiry_datetime": (now + timedelta(hours=4)).isoformat(),
                "status": "active",
            },
            headers=_auth(p_token),
        )
        assert response.status_code == 201
        listing_ids.append(response.json()["id"])

    unauthorized = client.post(
        "/api/recipes/suggest",
        json={"listing_ids": listing_ids},
    )
    assert unauthorized.status_code == 401

    suggestion = client.post(
        "/api/recipes/suggest",
        json={
            "listing_ids": listing_ids,
            "preferences": "quick meals",
            "max_recipes": 3,
        },
        headers=_auth(c_token),
    )
    assert suggestion.status_code == 200
    result = suggestion.json()
    assert result["source"] == "curated"
    assert "AI is not configured" in result["message"]
    assert {recipe["title"] for recipe in result["recipes"]} == {
        "Surplus Fruit Bowl",
        "Market Vegetable Skillet",
        "Surplus Vegetable Toast",
    }
    assert all(
        set(recipe["listing_ids"]).issubset(set(listing_ids))
        for recipe in result["recipes"]
    )
    assert all(recipe["ingredients"] and recipe["instructions"] for recipe in result["recipes"])
    assert any(
        ingredient["quantity"] == "4 pack currently listed"
        for recipe in result["recipes"]
        for ingredient in recipe["ingredients"]
    )

    recipe = result["recipes"][0]
    saved_response = client.post(
        "/api/recipes/saved",
        json={"recipe": recipe},
        headers=_auth(c_token),
    )
    assert saved_response.status_code == 201
    saved_id = saved_response.json()["id"]
    assert saved_response.json()["recipe"]["title"] == recipe["title"]

    duplicate_save = client.post(
        "/api/recipes/saved",
        json={"recipe": recipe},
        headers=_auth(c_token),
    )
    assert duplicate_save.status_code == 201
    assert duplicate_save.json()["id"] == saved_id
    assert len(client.get("/api/recipes/saved", headers=_auth(c_token)).json()) == 1
    assert client.get("/api/recipes/saved", headers=_auth(other_c_token)).json() == []
    assert client.delete(
        f"/api/recipes/saved/{saved_id}",
        headers=_auth(other_c_token),
    ).status_code == 404
    assert client.delete(
        f"/api/recipes/saved/{saved_id}",
        headers=_auth(c_token),
    ).status_code == 204
    assert client.get("/api/recipes/saved", headers=_auth(c_token)).json() == []
