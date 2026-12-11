"""Comprehensive tests for EcoBite SQLAlchemy schema, constraints, relationships, and transactions."""

from __future__ import annotations

import hashlib
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.schema import CreateIndex, CreateTable

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
for path in (BACKEND_DIR, ROOT_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from app.models import (  # noqa: E402
    Base,
    CarbonImpactRecord,
    ConsumerProfile,
    Favourite,
    FoodListing,
    NGO,
    Notification,
    Payment,
    PickupToken,
    ProducerProfile,
    Reservation,
    User,
)
from app.services.reservation_service import (  # noqa: E402
    InsufficientInventoryError,
    InvalidQuantityError,
    cancel_reservation_atomic,
    create_reservation_atomic,
)
from database.seeds.dev_seed import seed_development_data  # noqa: E402


@pytest.fixture()
def db_session() -> Session:
    """Provide an isolated in-memory SQLite session with foreign keys enforced."""
    engine = create_engine("sqlite:///:memory:", future=True)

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


def _create_sample_producer(db: Session, email: str = "seller@ecobite.test") -> ProducerProfile:
    user = User(
        name="Bakery Owner",
        email=email,
        password_hash="hashed-password",
        role="producer",
        phone="+91-9999999991",
    )
    db.add(user)
    db.flush()
    producer = ProducerProfile(
        user_id=user.id,
        business_name="Hearth Bakery",
        business_type="bakery",
        address="100 Feet Rd, Bengaluru",
        latitude=Decimal("12.978369"),
        longitude=Decimal("77.640836"),
        verification_status="verified",
    )
    db.add(producer)
    db.flush()
    return producer


def _create_sample_consumer(db: Session, email: str = "buyer@ecobite.test") -> ConsumerProfile:
    user = User(
        name="Consumer User",
        email=email,
        password_hash="hashed-password",
        role="consumer",
        phone="+91-9999999992",
    )
    db.add(user)
    db.flush()
    consumer = ConsumerProfile(
        user_id=user.id,
        saved_locations=[{"label": "Home", "latitude": 12.9718, "longitude": 77.6411}],
    )
    db.add(consumer)
    db.flush()
    return consumer


def _create_sample_listing(
    db: Session,
    producer_id: int,
    *,
    available_quantity: Decimal = Decimal("5.00"),
    original_price: Decimal = Decimal("300.00"),
    discounted_price: Decimal = Decimal("150.00"),
) -> FoodListing:
    now = datetime.now(timezone.utc)
    listing = FoodListing(
        producer_id=producer_id,
        food_name="Evening Pastry Box",
        category="bakery",
        description="Assorted fresh pastries",
        original_price=original_price,
        discounted_price=discounted_price,
        available_quantity=available_quantity,
        reserved_quantity=Decimal("0.00"),
        quantity_unit="box",
        unit_weight_kg=Decimal("0.7500"),
        carbon_factor_key="wheat_rye",
        expiry_datetime=now + timedelta(hours=6),
        pickup_start=now + timedelta(hours=1),
        pickup_end=now + timedelta(hours=3),
        status="active",
    )
    db.add(listing)
    db.flush()
    return listing


def test_all_fifteen_tables_registered():
    expected_tables = {
        "users",
        "producer_profiles",
        "consumer_profiles",
        "food_listings",
        "reservations",
        "payments",
        "pickup_tokens",
        "carbon_impact_records",
        "ngos",
        "favourites",
        "notifications",
        "revoked_tokens",
        "saved_recipes",
        "listing_reports",
        "admin_audit_logs",
    }
    assert expected_tables == set(Base.metadata.tables.keys())


def test_postgresql_ddl_compiles_cleanly():
    pg_dialect = postgresql.dialect()
    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=pg_dialect))
        assert f"CREATE TABLE {table.name}" in ddl
        for idx in table.indexes:
            idx_ddl = str(CreateIndex(idx).compile(dialect=pg_dialect))
            assert "CREATE" in idx_ddl


def test_all_relationships_end_to_end(db_session: Session):
    producer = _create_sample_producer(db_session)
    consumer = _create_sample_consumer(db_session)
    listing = _create_sample_listing(db_session, producer.id)

    ngo = NGO(
        organization_name="City Surplus NGO",
        contact="hello@ngo.test",
        address="Indiranagar, Bengaluru",
        verification_status="verified",
    )
    db_session.add(ngo)

    favourite = Favourite(consumer_id=consumer.id, producer_id=producer.id)
    db_session.add(favourite)

    notification = Notification(
        user_id=consumer.user.id,
        message="Welcome to EcoBite!",
    )
    db_session.add(notification)
    db_session.commit()

    reservation = create_reservation_atomic(
        db_session,
        consumer_id=consumer.id,
        listing_id=listing.id,
        quantity=2,
    )
    reservation.reservation_status = "redeemed"

    payment = Payment(
        reservation_id=reservation.id,
        gateway_order_id="order_test_123",
        gateway_payment_id="pay_test_123",
        amount=reservation.total_amount,
        payment_status="captured",
    )
    token = PickupToken(
        reservation_id=reservation.id,
        token_hash=hashlib.sha256(b"secret-qr-payload").hexdigest(),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=3),
        redeemed_at=datetime.now(timezone.utc),
        status="redeemed",
    )
    carbon = CarbonImpactRecord(
        reservation_id=reservation.id,
        food_category="bakery",
        rescued_quantity=Decimal("1.500"),
        quantity_unit="kg",
        source_quantity=Decimal("2.00"),
        source_quantity_unit="box",
        food_factor_key="wheat_rye",
        emission_factor=Decimal("1.5700"),
        emission_factor_source=(
            "Poore & Nemecek (2018), via Our World in Data; "
            "https://ourworldindata.org/grapher/ghg-per-kg-poore"
        ),
        emission_factor_version="Poore & Nemecek 2018 / OWID 2010 data",
        emission_factor_unit="kg CO2e/kg food",
        estimation_basis="Test estimate; not directly measured.",
        estimated_co2e=Decimal("2.3550"),
    )
    db_session.add_all([payment, token, carbon])
    db_session.commit()

    db_session.expire_all()
    loaded_reservation = db_session.scalar(select(Reservation).where(Reservation.id == reservation.id))
    assert loaded_reservation is not None
    assert loaded_reservation.consumer.user.email == "buyer@ecobite.test"
    assert loaded_reservation.listing.producer.business_name == "Hearth Bakery"
    assert loaded_reservation.listing.producer.user.email == "seller@ecobite.test"
    assert loaded_reservation.payment is not None
    assert loaded_reservation.payment.payment_status == "captured"
    assert loaded_reservation.payment.reservation.id == reservation.id
    assert loaded_reservation.pickup_token is not None
    assert loaded_reservation.pickup_token.status == "redeemed"
    assert loaded_reservation.pickup_token.reservation.id == reservation.id
    assert loaded_reservation.food_category_snapshot == "bakery"
    assert loaded_reservation.quantity_unit_snapshot == "box"
    assert loaded_reservation.unit_weight_kg_snapshot == Decimal("0.7500")
    assert loaded_reservation.carbon_factor_key_snapshot == "wheat_rye"
    assert loaded_reservation.carbon_impact_record is not None
    assert loaded_reservation.carbon_impact_record.estimated_co2e == Decimal("2.3550")
    assert loaded_reservation.carbon_impact_record.emission_factor_version == (
        "Poore & Nemecek 2018 / OWID 2010 data"
    )
    assert loaded_reservation.carbon_impact_record.reservation.id == reservation.id

    loaded_producer = db_session.scalar(select(ProducerProfile).where(ProducerProfile.id == producer.id))
    assert loaded_producer is not None
    assert loaded_producer.user.producer_profile.id == producer.id
    assert len(loaded_producer.food_listings) == 1
    assert len(loaded_producer.food_listings[0].reservations) == 1
    assert len(loaded_producer.favourited_by) == 1

    loaded_consumer = db_session.scalar(select(ConsumerProfile).where(ConsumerProfile.id == consumer.id))
    assert loaded_consumer is not None
    assert loaded_consumer.user.consumer_profile.id == consumer.id
    assert len(loaded_consumer.reservations) == 1
    assert len(loaded_consumer.favourites) == 1
    assert loaded_consumer.favourites[0].producer.id == producer.id
    assert len(loaded_consumer.user.notifications) == 1
    assert loaded_consumer.user.notifications[0].read_status is False
    assert loaded_consumer.user.created_at is not None

    loaded_ngo = db_session.scalar(select(NGO).where(NGO.organization_name == "City Surplus NGO"))
    assert loaded_ngo is not None
    assert loaded_ngo.verification_status == "verified"


def test_prevent_duplicate_email_registration(db_session: Session):
    _create_sample_producer(db_session, email="Duplicate@EcoBite.Test")
    db_session.commit()

    duplicate = User(
        name="Another User",
        email="duplicate@ecobite.test",
        password_hash="hash2",
        role="consumer",
    )
    db_session.add(duplicate)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_prevent_negative_prices_and_quantities(db_session: Session):
    producer = _create_sample_producer(db_session)
    db_session.commit()

    now = datetime.now(timezone.utc)

    # Negative available_quantity
    bad_qty = FoodListing(
        producer_id=producer.id,
        food_name="Bad Qty",
        category="bakery",
        original_price=Decimal("100.00"),
        discounted_price=Decimal("50.00"),
        available_quantity=Decimal("-1.00"),
        reserved_quantity=Decimal("0.00"),
        quantity_unit="box",
        expiry_datetime=now + timedelta(hours=4),
        pickup_start=now + timedelta(hours=1),
        pickup_end=now + timedelta(hours=2),
        status="active",
    )
    db_session.add(bad_qty)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Negative price
    bad_price = FoodListing(
        producer_id=producer.id,
        food_name="Bad Price",
        category="bakery",
        original_price=Decimal("100.00"),
        discounted_price=Decimal("-10.00"),
        available_quantity=Decimal("2.00"),
        reserved_quantity=Decimal("0.00"),
        quantity_unit="box",
        expiry_datetime=now + timedelta(hours=4),
        pickup_start=now + timedelta(hours=1),
        pickup_end=now + timedelta(hours=2),
        status="active",
    )
    db_session.add(bad_price)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Discounted price higher than original price
    bad_discount = FoodListing(
        producer_id=producer.id,
        food_name="Bad Discount",
        category="bakery",
        original_price=Decimal("100.00"),
        discounted_price=Decimal("120.00"),
        available_quantity=Decimal("2.00"),
        reserved_quantity=Decimal("0.00"),
        quantity_unit="box",
        expiry_datetime=now + timedelta(hours=4),
        pickup_start=now + timedelta(hours=1),
        pickup_end=now + timedelta(hours=2),
        status="active",
    )
    db_session.add(bad_discount)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_atomic_reservation_prevents_overselling_and_supports_cancel(db_session: Session):
    producer = _create_sample_producer(db_session)
    consumer = _create_sample_consumer(db_session)
    listing = _create_sample_listing(db_session, producer.id, available_quantity=Decimal("3.00"))
    db_session.commit()

    # Non-positive quantity rejected
    with pytest.raises(InvalidQuantityError):
        create_reservation_atomic(db_session, consumer_id=consumer.id, listing_id=listing.id, quantity=0)

    # First reservation reserves 2 of 3
    res1 = create_reservation_atomic(db_session, consumer_id=consumer.id, listing_id=listing.id, quantity=2)
    db_session.refresh(listing)
    assert listing.available_quantity == Decimal("1.00")
    assert listing.reserved_quantity == Decimal("2.00")
    assert listing.status == "active"
    assert res1.total_amount == Decimal("300.00")

    # Attempting to reserve 2 when only 1 remains must fail cleanly without modifying stock
    with pytest.raises(InsufficientInventoryError):
        create_reservation_atomic(db_session, consumer_id=consumer.id, listing_id=listing.id, quantity=2)
    db_session.refresh(listing)
    assert listing.available_quantity == Decimal("1.00")
    assert listing.reserved_quantity == Decimal("2.00")

    # Reserving final 1 marks listing sold_out
    res2 = create_reservation_atomic(db_session, consumer_id=consumer.id, listing_id=listing.id, quantity=1)
    db_session.refresh(listing)
    assert listing.available_quantity == Decimal("0.00")
    assert listing.reserved_quantity == Decimal("3.00")
    assert listing.status == "sold_out"
    assert res2.total_amount == Decimal("150.00")

    # Cancelling res2 restores 1 unit and reactivates listing
    cancelled = cancel_reservation_atomic(db_session, reservation_id=res2.id)
    db_session.refresh(listing)
    assert cancelled.reservation_status == "cancelled"
    assert listing.available_quantity == Decimal("1.00")
    assert listing.reserved_quantity == Decimal("2.00")
    assert listing.status == "active"


def test_dev_seed_is_idempotent_and_non_destructive(db_session: Session):
    with db_session.begin():
        first_run = seed_development_data(db_session)
    assert first_run["inserted_records"] == 13

    with db_session.begin():
        second_run = seed_development_data(db_session)
    assert second_run["inserted_records"] == 0
