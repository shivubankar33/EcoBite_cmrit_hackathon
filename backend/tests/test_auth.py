"""End-to-end tests for EcoBite authentication, JWT security, profile management, and RBAC."""

from __future__ import annotations

import json
import sys
from collections.abc import Generator
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import anyio
import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core import create_admin  # noqa: E402
from app.core.database import get_db  # noqa: E402
from app.core.security import create_access_token, hash_password, verify_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import AdminAuditLog, Base, FoodListing, User  # noqa: E402


@dataclass
class SimpleResponse:
    """Lightweight HTTP response wrapper returned by the ASGI test helper."""

    status_code: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))


class ASGITestClient:
    """Minimal synchronous ASGI client using anyio (no external httpx dependency needed)."""

    def __init__(self, asgi_app) -> None:
        self.app = asgi_app

    def request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> SimpleResponse:
        parsed_path = urlsplit(path)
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
            "path": parsed_path.path,
            "raw_path": parsed_path.path.encode("ascii"),
            "query_string": parsed_path.query.encode("ascii"),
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

    def patch(
        self,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> SimpleResponse:
        return self.request("PATCH", path, json_body=json, headers=headers)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Provide an isolated SQLite in-memory database shared across test requests."""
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
    """Return an ASGI test client wired to the isolated test DB session."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield ASGITestClient(app)
    finally:
        app.dependency_overrides.clear()


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _seed_admin(db: Session, email: str = "admin@ecobite.example") -> User:
    admin = User(
        name="Platform Admin",
        email=email,
        password_hash=hash_password("AdminPass123"),
        role="admin",
        phone="+91 9800000001",
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def test_valid_consumer_and_producer_registration(client: ASGITestClient, db_session: Session):
    consumer_res = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Maya Sharma",
            "email": "Maya.Sharma@EcoBite.Example",
            "password": "StrongPassword1",
            "phone": "+91 9876543210",
        },
    )
    assert consumer_res.status_code == 201
    consumer_data = consumer_res.json()
    assert consumer_data["token_type"] == "bearer"
    assert consumer_data["access_token"]
    assert consumer_data["user"]["role"] == "consumer"
    assert consumer_data["user"]["email"] == "maya.sharma@ecobite.example"
    assert consumer_data["user"]["consumer_profile"] is not None

    stored_consumer = db_session.scalar(
        select(User).where(User.email == "maya.sharma@ecobite.example")
    )
    assert stored_consumer is not None
    assert stored_consumer.password_hash != "StrongPassword1"
    assert stored_consumer.password_hash.startswith("$2")
    assert verify_password("StrongPassword1", stored_consumer.password_hash)

    producer_res = client.post(
        "/api/v1/auth/register/producer",
        json={
            "name": "Rohan Kapoor",
            "email": "rohan@hearthbakery.example",
            "password": "BakeryUser99",
            "phone": "+91 9988776655",
            "business_name": "Hearth Bakery",
            "business_type": "bakery",
            "address": "100 Feet Road, Indiranagar, Bengaluru",
        },
    )
    assert producer_res.status_code == 201
    producer_data = producer_res.json()
    assert producer_data["user"]["role"] == "producer"
    assert producer_data["user"]["producer_profile"]["business_name"] == "Hearth Bakery"
    assert producer_data["user"]["producer_profile"]["business_type"] == "bakery"
    assert producer_data["user"]["producer_profile"]["verification_status"] == "pending"


def test_duplicate_email_registration_rejected(client: ASGITestClient):
    payload = {
        "name": "First Consumer",
        "email": "duplicate@ecobite.example",
        "password": "Password123",
        "phone": "9876543210",
    }
    first = client.post("/api/v1/auth/register/consumer", json=payload)
    assert first.status_code == 201

    # Case-insensitive duplicate across consumer/producer registration
    second = client.post(
        "/api/v1/auth/register/consumer",
        json={**payload, "email": "DUPLICATE@ecobite.example"},
    )
    assert second.status_code == 409
    assert "already exists" in second.json()["detail"].lower()

    producer_dup = client.post(
        "/api/v1/auth/register/producer",
        json={
            "name": "Producer Dup",
            "email": "Duplicate@EcoBite.Example",
            "password": "Password123",
            "phone": "9876543211",
            "business_name": "Dup Cafe",
            "business_type": "cafe",
            "address": "MG Road, Bengaluru",
        },
    )
    assert producer_dup.status_code == 409


@pytest.mark.parametrize(
    "bad_password,expected_fragment",
    [
        ("Short1", "at least 8 characters"),
        ("alllowercase1", "uppercase"),
        ("ALLUPPERCASE1", "lowercase"),
        ("NoDigitsHere", "digit"),
        ("A1" + ("x" * 80), "72 bytes"),
    ],
)
def test_invalid_password_rejected_with_meaningful_error(
    client: ASGITestClient,
    bad_password: str,
    expected_fragment: str,
):
    res = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Test User",
            "email": "pwtest@ecobite.example",
            "password": bad_password,
            "phone": "9876543210",
        },
    )
    assert res.status_code == 422
    detail_text = json.dumps(res.json()["detail"]).lower()
    assert expected_fragment in detail_text


def test_valid_and_invalid_login(client: ASGITestClient):
    client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Login User",
            "email": "login@ecobite.example",
            "password": "ValidPassword1",
            "phone": "9123456789",
        },
    )

    valid_login = client.post(
        "/api/v1/auth/login",
        json={"email": "LOGIN@ecobite.example", "password": "ValidPassword1"},
    )
    assert valid_login.status_code == 200
    body = valid_login.json()
    assert body["access_token"]
    assert body["user"]["role"] == "consumer"

    wrong_password = client.post(
        "/api/v1/auth/login",
        json={"email": "login@ecobite.example", "password": "WrongPassword1"},
    )
    assert wrong_password.status_code == 401
    assert wrong_password.json()["detail"] == "Invalid email or password."

    unknown_email = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@ecobite.example", "password": "ValidPassword1"},
    )
    assert unknown_email.status_code == 401
    assert unknown_email.json()["detail"] == "Invalid email or password."


def test_unauthorized_route_access_and_token_expiration_and_logout(
    client: ASGITestClient,
    db_session: Session,
):
    # Missing token
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/consumer/dashboard").status_code == 401
    assert client.get("/api/v1/producer/dashboard").status_code == 401
    assert client.get("/api/v1/admin/dashboard").status_code == 401

    # Malformed token
    bad_token_res = client.get("/api/v1/auth/me", headers=_auth_header("not.a.jwt"))
    assert bad_token_res.status_code == 401

    # Register consumer & inspect /auth/me
    reg = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Session User",
            "email": "session@ecobite.example",
            "password": "SessionPass1",
            "phone": "9876543210",
        },
    )
    token = reg.json()["access_token"]
    user_id = reg.json()["user"]["id"]

    me_res = client.get("/api/v1/auth/me", headers=_auth_header(token))
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "session@ecobite.example"

    # Expired token rejected
    expired_token, _, _ = create_access_token(
        user_id=user_id,
        email="session@ecobite.example",
        role="consumer",
        expires_delta=timedelta(minutes=-5),
    )
    expired_res = client.get("/api/v1/auth/me", headers=_auth_header(expired_token))
    assert expired_res.status_code == 401
    assert "expired" in expired_res.json()["detail"].lower()

    # Explicit logout revokes active token
    logout_res = client.post("/api/v1/auth/logout", headers=_auth_header(token))
    assert logout_res.status_code == 200

    revoked_res = client.get("/api/v1/auth/me", headers=_auth_header(token))
    assert revoked_res.status_code == 401
    assert "logged out" in revoked_res.json()["detail"].lower()


def test_role_based_access_and_admin_security(client: ASGITestClient, db_session: Session):
    consumer_token = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Consumer One",
            "email": "c1@ecobite.example",
            "password": "Password123",
            "phone": "9876543210",
        },
    ).json()["access_token"]

    producer_reg = client.post(
        "/api/v1/auth/register/producer",
        json={
            "name": "Producer One",
            "email": "p1@ecobite.example",
            "password": "Password123",
            "phone": "9876543211",
            "business_name": "GreenLeaf Market",
            "business_type": "grocery",
            "address": "Koramangala, Bengaluru",
        },
    ).json()
    producer_token = producer_reg["access_token"]
    producer_profile_id = producer_reg["user"]["producer_profile"]["id"]

    _seed_admin(db_session, email="rootadmin@ecobite.example")
    admin_token = client.post(
        "/api/v1/auth/login",
        json={"email": "rootadmin@ecobite.example", "password": "AdminPass123"},
    ).json()["access_token"]

    # Consumer allowed on consumer portal, forbidden on producer & admin portals
    assert client.get("/api/v1/consumer/dashboard", headers=_auth_header(consumer_token)).status_code == 200
    assert client.get("/api/v1/producer/dashboard", headers=_auth_header(consumer_token)).status_code == 403
    assert client.get("/api/v1/admin/dashboard", headers=_auth_header(consumer_token)).status_code == 403

    # Producer allowed on producer portal, forbidden on consumer & admin portals
    assert client.get("/api/v1/producer/dashboard", headers=_auth_header(producer_token)).status_code == 200
    assert client.get("/api/v1/consumer/dashboard", headers=_auth_header(producer_token)).status_code == 403
    assert client.get("/api/v1/admin/dashboard", headers=_auth_header(producer_token)).status_code == 403

    # Admin allowed on admin portal, forbidden on consumer & producer portals
    admin_dashboard = client.get(
        "/api/v1/admin/dashboard",
        headers=_auth_header(admin_token),
    )
    assert admin_dashboard.status_code == 200
    admin_impact = admin_dashboard.json()["impact"]
    assert admin_impact["completed_pickups"] == 0
    assert len(admin_impact["monthly_impact"]) == 12
    assert admin_impact["data_mode"] == "DEVELOPMENT / SAMPLE DATA"
    assert client.get("/api/v1/consumer/dashboard", headers=_auth_header(admin_token)).status_code == 403
    assert client.get("/api/v1/producer/dashboard", headers=_auth_header(admin_token)).status_code == 403

    # Public registration cannot pass role='admin'
    sneaky_register = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Sneaky",
            "email": "sneaky@ecobite.example",
            "password": "Password123",
            "phone": "9876543212",
            "role": "admin",
        },
    )
    assert sneaky_register.status_code == 422

    # Non-admins cannot create admin accounts
    new_admin_payload = {
        "name": "Second Admin",
        "email": "admin2@ecobite.example",
        "password": "AdminPassword9",
        "phone": "+91 9811111111",
    }
    assert (
        client.post("/api/v1/admin/users", json=new_admin_payload, headers=_auth_header(consumer_token)).status_code
        == 403
    )
    assert (
        client.post("/api/v1/admin/users", json=new_admin_payload, headers=_auth_header(producer_token)).status_code
        == 403
    )

    # Admin can create another admin and verify producers
    created_admin = client.post(
        "/api/v1/admin/users",
        json=new_admin_payload,
        headers=_auth_header(admin_token),
    )
    assert created_admin.status_code == 201
    assert created_admin.json()["role"] == "admin"

    verify_res = client.patch(
        f"/api/v1/admin/producers/{producer_profile_id}/verification",
        json={"verification_status": "verified"},
        headers=_auth_header(admin_token),
    )
    assert verify_res.status_code == 200
    assert verify_res.json()["verification_status"] == "verified"


def test_admin_user_controls_are_authorized_and_suspend_sessions(
    client: ASGITestClient,
    db_session: Session,
):
    consumer = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Manageable Consumer",
            "email": "manage.consumer@ecobite.example",
            "password": "ConsumerPass123",
            "phone": "9876543210",
        },
    ).json()
    consumer_token = consumer["access_token"]
    admin = _seed_admin(db_session)
    admin_token = client.post(
        "/api/v1/auth/login",
        json={"email": admin.email, "password": "AdminPass123"},
    ).json()["access_token"]

    dashboard = client.get("/api/v1/admin/dashboard", headers=_auth_header(admin_token))
    assert dashboard.status_code == 200
    stats = dashboard.json()["stats"]
    assert stats["total_users"] == 2
    assert stats["consumers"] == 1
    assert stats["admins"] == 1
    assert stats["active_listings"] == 0
    assert stats["completed_reservations"] == 0
    assert stats["total_payments"] == 0

    search = client.get(
        "/api/v1/admin/users?q=Manageable&role=consumer",
        headers=_auth_header(admin_token),
    )
    assert search.status_code == 200
    assert search.json()["total"] == 1
    target_id = search.json()["users"][0]["id"]

    suspended = client.patch(
        f"/api/v1/admin/users/{target_id}/status",
        json={"is_active": False},
        headers=_auth_header(admin_token),
    )
    assert suspended.status_code == 200
    assert suspended.json()["is_active"] is False
    assert client.get("/api/v1/auth/me", headers=_auth_header(consumer_token)).status_code == 403
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "manage.consumer@ecobite.example", "password": "ConsumerPass123"},
    )
    assert login.status_code == 403

    reactivated = client.patch(
        f"/api/v1/admin/users/{target_id}/status",
        json={"is_active": True},
        headers=_auth_header(admin_token),
    )
    assert reactivated.status_code == 200
    assert reactivated.json()["is_active"] is True
    assert client.get("/api/v1/auth/me", headers=_auth_header(consumer_token)).status_code == 200
    assert db_session.query(AdminAuditLog).count() == 2

    forbidden = client.get("/api/v1/admin/users", headers=_auth_header(consumer_token))
    assert forbidden.status_code == 403
    self_suspend = client.patch(
        f"/api/v1/admin/users/{admin.id}/status",
        json={"is_active": False},
        headers=_auth_header(admin_token),
    )
    assert self_suspend.status_code == 409


def test_admin_moderation_ngo_and_audit_workflows(
    client: ASGITestClient,
    db_session: Session,
):
    consumer = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Report Consumer",
            "email": "report.consumer@ecobite.example",
            "password": "ConsumerPass123",
            "phone": "9876543210",
        },
    ).json()
    producer = client.post(
        "/api/v1/auth/register/producer",
        json={
            "name": "Report Producer",
            "email": "report.producer@ecobite.example",
            "password": "ProducerPass123",
            "phone": "9876543211",
            "business_name": "Reported Bakery",
            "business_type": "bakery",
            "address": "Indiranagar, Bengaluru",
        },
    ).json()
    admin = _seed_admin(db_session)
    admin_token = client.post(
        "/api/v1/auth/login",
        json={"email": admin.email, "password": "AdminPass123"},
    ).json()["access_token"]
    producer_id = producer["user"]["producer_profile"]["id"]
    now = datetime.now(timezone.utc)
    listing = FoodListing(
        producer_id=producer_id,
        food_name="Surplus Bread",
        category="bakery",
        description="Fresh leftover bread",
        original_price=Decimal("100.00"),
        discounted_price=Decimal("50.00"),
        available_quantity=Decimal("4.00"),
        quantity_unit="kg",
        expiry_datetime=now + timedelta(hours=5),
        pickup_start=now + timedelta(hours=1),
        pickup_end=now + timedelta(hours=4),
        status="active",
    )
    db_session.add(listing)
    db_session.commit()
    dashboard = client.get("/api/v1/admin/dashboard", headers=_auth_header(admin_token))
    assert dashboard.status_code == 200
    assert dashboard.json()["stats"]["active_listings"] == 1

    suspended = client.patch(
        f"/api/v1/admin/users/{producer['user']['id']}/status",
        json={"is_active": False},
        headers=_auth_header(admin_token),
    )
    assert suspended.status_code == 200
    marketplace = client.get(
        "/api/v1/consumer/listings",
        headers=_auth_header(consumer["access_token"]),
    )
    assert marketplace.status_code == 200
    assert marketplace.json()["listings"] == []
    hidden_detail = client.get(
        f"/api/v1/consumer/listings/{listing.id}",
        headers=_auth_header(consumer["access_token"]),
    )
    assert hidden_detail.status_code == 404
    rejected_reservation = client.post(
        "/api/v1/consumer/reservations",
        json={"listing_id": listing.id, "quantity": "1.00", "payment_method": "upi_demo"},
        headers=_auth_header(consumer["access_token"]),
    )
    assert rejected_reservation.status_code == 400
    reactivated = client.patch(
        f"/api/v1/admin/users/{producer['user']['id']}/status",
        json={"is_active": True},
        headers=_auth_header(admin_token),
    )
    assert reactivated.status_code == 200

    report = client.post(
        f"/api/v1/consumer/listings/{listing.id}/report",
        json={"reason": "The listing information appears to be inaccurate."},
        headers=_auth_header(consumer["access_token"]),
    )
    assert report.status_code == 201
    report_id = report.json()["id"]
    duplicate = client.post(
        f"/api/v1/consumer/listings/{listing.id}/report",
        json={"reason": "The listing information appears to be inaccurate."},
        headers=_auth_header(consumer["access_token"]),
    )
    assert duplicate.status_code == 409

    report_list = client.get("/api/v1/admin/reports", headers=_auth_header(admin_token))
    assert report_list.status_code == 200
    assert report_list.json()["total"] == 1
    assert report_list.json()["reports"][0]["food_name"] == "Surplus Bread"

    moderated = client.patch(
        f"/api/v1/admin/reports/{report_id}",
        json={"decision": "review", "admin_note": "Reviewed against the listing."},
        headers=_auth_header(admin_token),
    )
    assert moderated.status_code == 200
    assert moderated.json()["status"] == "reviewed"

    removed = client.post(
        f"/api/v1/admin/listings/{listing.id}/remove",
        headers=_auth_header(admin_token),
    )
    assert removed.status_code == 200
    assert removed.json()["status"] == "cancelled"

    ngo = client.post(
        "/api/v1/admin/ngos",
        json={
            "organization_name": "Community Food Network",
            "contact": "contact@community.test",
            "address": "Bengaluru",
        },
        headers=_auth_header(admin_token),
    )
    assert ngo.status_code == 201
    ngo_id = ngo.json()["id"]
    verified = client.patch(
        f"/api/v1/admin/ngos/{ngo_id}/verification",
        json={"verification_status": "verified"},
        headers=_auth_header(admin_token),
    )
    assert verified.status_code == 200
    assert verified.json()["verification_status"] == "verified"

    logs = client.get("/api/v1/admin/audit-logs", headers=_auth_header(admin_token))
    assert logs.status_code == 200
    actions = [item["action"] for item in logs.json()["logs"]]
    assert "listing_report_reviewed" in actions
    assert "listing_removed" in actions
    assert "ngo_created" in actions
    assert "ngo_verification_changed" in actions


def test_profile_management_and_password_change(client: ASGITestClient):
    consumer_token = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Profile Consumer",
            "email": "profile@ecobite.example",
            "password": "OldPassword1",
            "phone": "9000000010",
        },
    ).json()["access_token"]

    update_res = client.patch(
        "/api/v1/auth/me",
        json={
            "name": "Profile Consumer Updated",
            "phone": "+91 9000000099",
            "saved_locations": [
                {"label": "Home", "address": "Indiranagar 12th Main, Bengaluru"}
            ],
        },
        headers=_auth_header(consumer_token),
    )
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["name"] == "Profile Consumer Updated"
    assert updated["phone"] == "+91 9000000099"
    assert len(updated["consumer_profile"]["saved_locations"]) == 1

    # Consumer cannot update producer business fields
    forbidden_update = client.patch(
        "/api/v1/auth/me",
        json={"business_name": "Fake Store"},
        headers=_auth_header(consumer_token),
    )
    assert forbidden_update.status_code == 403

    # Wrong current password rejected
    bad_pw_change = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "WrongPassword1", "new_password": "NewPassword2"},
        headers=_auth_header(consumer_token),
    )
    assert bad_pw_change.status_code == 400

    # Valid password change works and allows login with new password
    good_pw_change = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "OldPassword1", "new_password": "NewPassword2"},
        headers=_auth_header(consumer_token),
    )
    assert good_pw_change.status_code == 200

    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "profile@ecobite.example", "password": "OldPassword1"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "profile@ecobite.example", "password": "NewPassword2"},
    )
    assert new_login.status_code == 200


def test_cli_admin_provisioning(db_session: Session, monkeypatch: pytest.MonkeyPatch):
    class _CtxSession:
        def __enter__(self) -> Session:
            return db_session

        def __exit__(self, *_args) -> None:
            return None

    monkeypatch.setattr(create_admin, "SessionLocal", lambda: _CtxSession())
    exit_code = create_admin.main(
        [
            "--name",
            "CLI Admin",
            "--email",
            "cli.admin@ecobite.example",
            "--password",
            "CliAdminPass1",
            "--phone",
            "+91 9822222222",
        ]
    )
    assert exit_code == 0

    created = db_session.scalar(select(User).where(User.email == "cli.admin@ecobite.example"))
    assert created is not None
    assert created.role == "admin"
    assert verify_password("CliAdminPass1", created.password_hash)


def test_forgot_password_email_code_and_reset_flow(client: ASGITestClient):
    reg = client.post(
        "/api/v1/auth/register/consumer",
        json={
            "name": "Reset User",
            "email": "reset.user@ecobite.example",
            "password": "OldPassword1",
            "phone": "+91 9811112233",
        },
    )
    assert reg.status_code == 201

    # Unknown email still returns generic 200 without leaking existence or code
    unknown_req = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nobody@ecobite.example"},
    )
    assert unknown_req.status_code == 200
    assert unknown_req.json()["dev_verification_code"] is None

    # Request reset code for registered user
    forgot_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "reset.user@ecobite.example"},
    )
    assert forgot_res.status_code == 200
    code = forgot_res.json()["dev_verification_code"]
    assert code is not None and len(code) == 6 and code.isdigit()

    # Wrong code rejected
    bad_reset = client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "reset.user@ecobite.example",
            "code": "000000" if code != "000000" else "999999",
            "new_password": "NewPassword2",
        },
    )
    assert bad_reset.status_code == 400

    # Valid code resets password
    good_reset = client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "reset.user@ecobite.example",
            "code": code,
            "new_password": "NewPassword2",
        },
    )
    assert good_reset.status_code == 200

    # Old password fails, new password succeeds
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset.user@ecobite.example", "password": "OldPassword1"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset.user@ecobite.example", "password": "NewPassword2"},
    )
    assert new_login.status_code == 200

    # Reusing the same code is rejected
    reuse_reset = client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "reset.user@ecobite.example",
            "code": code,
            "new_password": "AnotherPassword3",
        },
    )
    assert reuse_reset.status_code == 400
