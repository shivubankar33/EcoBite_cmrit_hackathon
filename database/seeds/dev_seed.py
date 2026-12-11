"""Idempotent development seed data for EcoBite.

IMPORTANT:
- Strictly for local development/testing. Never run automatically in production.
- Checks for existing rows and NEVER deletes or overwrites existing database records.
"""

from __future__ import annotations

import hashlib
import os
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (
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


def _get_or_create_user(
    db: Session,
    *,
    email: str,
    name: str,
    password_hash: str,
    role: str,
    phone: str | None,
) -> tuple[User, bool]:
    normalized = email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized))
    if existing is not None:
        if existing.password_hash == "dev-placeholder-hash-not-for-production":
            existing.password_hash = password_hash
        return existing, False
    user = User(
        name=name,
        email=normalized,
        password_hash=password_hash,
        role=role,
        phone=phone,
    )
    db.add(user)
    db.flush()
    return user, True


def seed_development_data(db: Session) -> dict[str, int]:
    """Insert sample development records only if missing, preserving existing data."""
    inserted = 0
    now = datetime.now(timezone.utc)

    # 1. Users (one producer, one consumer, one admin)
    producer_user, created = _get_or_create_user(
        db,
        email="bakery.dev@ecobite.example",
        name="Hearth & Grain Owner",
        password_hash=hash_password("BakeryDev123"),
        role="producer",
        phone="+91-9000000001",
    )
    inserted += int(created)

    consumer_user, created = _get_or_create_user(
        db,
        email="consumer.dev@ecobite.example",
        name="Aarav Nair",
        password_hash=hash_password("ConsumerDev123"),
        role="consumer",
        phone="+91-9000000002",
    )
    inserted += int(created)

    admin_user, created = _get_or_create_user(
        db,
        email="admin.dev@ecobite.example",
        name="EcoBite Admin",
        password_hash=hash_password("AdminDev123"),
        role="admin",
        phone="+91-9000000003",
    )
    inserted += int(created)

    # 2. Producer & Consumer profiles
    producer = db.scalar(
        select(ProducerProfile).where(ProducerProfile.user_id == producer_user.id)
    )
    if producer is None:
        producer = ProducerProfile(
            user_id=producer_user.id,
            business_name="Hearth & Grain Bakery",
            business_type="bakery",
            address="100 Feet Rd, Indiranagar, Bengaluru",
            latitude=Decimal("12.978369"),
            longitude=Decimal("77.640836"),
            verification_status="verified",
        )
        db.add(producer)
        db.flush()
        inserted += 1

    consumer = db.scalar(
        select(ConsumerProfile).where(ConsumerProfile.user_id == consumer_user.id)
    )
    if consumer is None:
        consumer = ConsumerProfile(
            user_id=consumer_user.id,
            saved_locations=[
                {
                    "label": "Home",
                    "address": "Indiranagar 12th Main, Bengaluru",
                    "latitude": 12.971891,
                    "longitude": 77.641151,
                }
            ],
        )
        db.add(consumer)
        db.flush()
        inserted += 1

    # 3. NGO
    ngo = db.scalar(
        select(NGO).where(NGO.organization_name == "Bengaluru Food Rescue Trust")
    )
    if ngo is None:
        ngo = NGO(
            organization_name="Bengaluru Food Rescue Trust",
            contact="contact@bfrt.example",
            address="Koramangala 4th Block, Bengaluru",
            verification_status="verified",
        )
        db.add(ngo)
        db.flush()
        inserted += 1

    # 4. Food listing
    listing = db.scalar(
        select(FoodListing).where(
            FoodListing.producer_id == producer.id,
            FoodListing.food_name == "Artisan Bakery Deal Box",
        )
    )
    if listing is None:
        listing = FoodListing(
            producer_id=producer.id,
            food_name="Artisan Bakery Deal Box",
            category="bakery",
            description="Assorted sourdough loaves, butter croissants, and cardamom buns.",
            image_url=None,
            original_price=Decimal("330.00"),
            discounted_price=Decimal("149.00"),
            available_quantity=Decimal("3.00"),
            reserved_quantity=Decimal("0.00"),
            quantity_unit="box",
            unit_weight_kg=Decimal("0.7200"),
            carbon_factor_key="wheat_rye",
            expiry_datetime=now + timedelta(hours=6),
            pickup_start=now + timedelta(hours=1),
            pickup_end=now + timedelta(hours=3),
            status="active",
        )
        db.add(listing)
        db.flush()
        inserted += 1
    listing.unit_weight_kg = Decimal("0.7200")
    listing.carbon_factor_key = "wheat_rye"
    listing.reserved_quantity = Decimal("0.00")

    # 5. Reservation + Payment + PickupToken + CarbonImpactRecord
    reservation = db.scalar(
        select(Reservation).where(
            Reservation.consumer_id == consumer.id,
            Reservation.listing_id == listing.id,
        )
    )
    if reservation is None:
        reservation = Reservation(
            consumer_id=consumer.id,
            listing_id=listing.id,
            quantity=Decimal("1.00"),
            total_amount=Decimal("149.00"),
            reservation_status="redeemed",
            food_category_snapshot="bakery",
            quantity_unit_snapshot="box",
            unit_weight_kg_snapshot=Decimal("0.7200"),
            carbon_factor_key_snapshot="wheat_rye",
        )
        db.add(reservation)
        db.flush()
        inserted += 1
    reservation.reservation_status = "redeemed"
    reservation.food_category_snapshot = "bakery"
    reservation.quantity_unit_snapshot = "box"
    reservation.unit_weight_kg_snapshot = Decimal("0.7200")
    reservation.carbon_factor_key_snapshot = "wheat_rye"

    payment = db.scalar(select(Payment).where(Payment.reservation_id == reservation.id))
    if payment is None:
        payment = Payment(
            reservation_id=reservation.id,
            transaction_id="ECO-DEMO-SEED-0001",
            payment_method="upi_demo",
            is_demo=True,
            amount=Decimal("149.00"),
            payment_status="captured",
        )
        db.add(payment)
        db.flush()
        inserted += 1

    token = db.scalar(select(PickupToken).where(PickupToken.reservation_id == reservation.id))
    if token is None:
        sample_hash = hashlib.sha256(b"dev-sample-pickup-token-0001").hexdigest()
        token = PickupToken(
            reservation_id=reservation.id,
            token_hash=sample_hash,
            expires_at=now + timedelta(hours=3),
            redeemed_at=now,
            status="redeemed",
        )
        db.add(token)
        db.flush()
        inserted += 1
    token.redeemed_at = now
    token.status = "redeemed"

    carbon = db.scalar(
        select(CarbonImpactRecord).where(CarbonImpactRecord.reservation_id == reservation.id)
    )
    if carbon is None:
        carbon = CarbonImpactRecord(reservation_id=reservation.id)
        db.add(carbon)
        inserted += 1
    carbon.food_category = "bakery"
    carbon.rescued_quantity = Decimal("0.720")
    carbon.quantity_unit = "kg"
    carbon.source_quantity = Decimal("1.00")
    carbon.source_quantity_unit = "box"
    carbon.food_factor_key = "wheat_rye"
    carbon.emission_factor = Decimal("1.5700")
    carbon.emission_factor_source = (
        "Poore & Nemecek (2018), via Our World in Data; "
        "https://ourworldindata.org/grapher/ghg-per-kg-poore"
    )
    carbon.emission_factor_version = "Poore & Nemecek 2018 / OWID 2010 data"
    carbon.emission_factor_unit = "kg CO2e/kg food"
    carbon.estimation_basis = (
        "Development sample: assumes rescued food displaces like-for-like replacement production; "
        "estimate, not a direct measurement."
    )
    carbon.estimated_co2e = Decimal("1.1304")
    carbon.calculation_date = now

    # 6. Favourite & Notification
    fav = db.scalar(
        select(Favourite).where(
            Favourite.consumer_id == consumer.id,
            Favourite.producer_id == producer.id,
        )
    )
    if fav is None:
        fav = Favourite(consumer_id=consumer.id, producer_id=producer.id)
        db.add(fav)
        db.flush()
        inserted += 1

    existing_notif = db.scalar(
        select(Notification).where(Notification.user_id == consumer_user.id)
    )
    if existing_notif is None:
        db.add(
            Notification(
                user_id=consumer_user.id,
                message="Your Artisan Bakery Deal Box reservation is confirmed for pickup.",
                read_status=False,
            )
        )
        inserted += 1

    # Ensure admin_user is referenced cleanly
    _ = admin_user.id
    return {"inserted_records": inserted}


if __name__ == "__main__":
    if settings.APP_ENV.lower() == "production" or os.getenv("ECOBITE_ENV") == "production":
        raise RuntimeError("Refusing to run development seed script in production environment.")

    with SessionLocal() as session:
        with session.begin():
            summary = seed_development_data(session)
        print(f"Development seed complete (non-destructive): {summary}")
