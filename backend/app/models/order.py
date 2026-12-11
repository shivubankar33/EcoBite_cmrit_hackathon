"""Reservation, payment, and QR pickup token ORM models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import utcnow

if TYPE_CHECKING:
    from app.models.impact import CarbonImpactRecord
    from app.models.listing import FoodListing
    from app.models.user import ConsumerProfile


class Reservation(Base):
    """Consumer reservation of a specific quantity from a surplus food listing."""

    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_reservations_quantity_positive"),
        CheckConstraint("total_amount >= 0", name="ck_reservations_total_amount_non_negative"),
        CheckConstraint(
            "reservation_status IN ('pending', 'confirmed', 'redeemed', 'cancelled', 'expired')",
            name="ck_reservations_status",
        ),
        Index("ix_reservations_consumer_created", "consumer_id", "created_at"),
        Index("ix_reservations_listing_status", "listing_id", "reservation_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    consumer_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("consumer_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    listing_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("food_listings.id", ondelete="RESTRICT"),
        nullable=False,
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    food_category_snapshot: Mapped[str | None] = mapped_column(String(64), nullable=True)
    quantity_unit_snapshot: Mapped[str | None] = mapped_column(String(32), nullable=True)
    unit_weight_kg_snapshot: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    carbon_factor_key_snapshot: Mapped[str | None] = mapped_column(String(64), nullable=True)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    reservation_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="pending",
        server_default="pending",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    consumer: Mapped[ConsumerProfile] = relationship(
        "ConsumerProfile",
        back_populates="reservations",
    )
    listing: Mapped[FoodListing] = relationship(
        "FoodListing",
        back_populates="reservations",
    )
    payment: Mapped[Payment | None] = relationship(
        "Payment",
        back_populates="reservation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    pickup_token: Mapped[PickupToken | None] = relationship(
        "PickupToken",
        back_populates="reservation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    carbon_impact_record: Mapped[CarbonImpactRecord | None] = relationship(
        "CarbonImpactRecord",
        back_populates="reservation",
        uselist=False,
        cascade="all, delete-orphan",
    )


class Payment(Base):
    """Simulated or historical payment transaction linked to a reservation."""

    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("reservation_id", name="uq_payments_reservation_id"),
        UniqueConstraint("gateway_order_id", name="uq_payments_gateway_order_id"),
        UniqueConstraint("gateway_payment_id", name="uq_payments_gateway_payment_id"),
        CheckConstraint("amount >= 0", name="ck_payments_amount_non_negative"),
        CheckConstraint(
            "payment_method IS NULL OR payment_method IN ('upi_demo', 'card_demo')",
            name="ck_payments_method",
        ),
        CheckConstraint(
            "payment_status IN ('pending', 'created', 'authorized', 'captured', 'failed', 'refunded')",
            name="ck_payments_status",
        ),
        UniqueConstraint("transaction_id", name="uq_payments_transaction_id"),
        Index("ix_payments_status", "payment_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reservation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reservations.id", ondelete="CASCADE"),
        nullable=False,
    )
    gateway_order_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    gateway_payment_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    transaction_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payment_method: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_demo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    payment_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    reservation: Mapped[Reservation] = relationship("Reservation", back_populates="payment")


class PickupToken(Base):
    """Hashed single-use QR pickup verification token for a confirmed reservation."""

    __tablename__ = "pickup_tokens"
    __table_args__ = (
        UniqueConstraint("reservation_id", name="uq_pickup_tokens_reservation_id"),
        UniqueConstraint("token_hash", name="uq_pickup_tokens_token_hash"),
        CheckConstraint(
            "status IN ('active', 'redeemed', 'expired', 'revoked')",
            name="ck_pickup_tokens_status",
        ),
        Index("ix_pickup_tokens_status_expires", "status", "expires_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reservation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reservations.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    redeemed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="active",
        server_default="active",
    )

    reservation: Mapped[Reservation] = relationship("Reservation", back_populates="pickup_token")
