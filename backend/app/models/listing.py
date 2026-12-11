"""Surplus food listing ORM model."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import utcnow

if TYPE_CHECKING:
    from app.models.order import Reservation
    from app.models.user import ProducerProfile


class FoodListing(Base):
    """Surplus food deal posted by a verified producer."""

    __tablename__ = "food_listings"
    __table_args__ = (
        CheckConstraint("original_price >= 0", name="ck_food_listings_original_price_non_negative"),
        CheckConstraint("discounted_price >= 0", name="ck_food_listings_discounted_price_non_negative"),
        CheckConstraint(
            "discounted_price <= original_price",
            name="ck_food_listings_discount_lte_original",
        ),
        CheckConstraint(
            "available_quantity >= 0",
            name="ck_food_listings_available_qty_non_negative",
        ),
        CheckConstraint(
            "reserved_quantity >= 0",
            name="ck_food_listings_reserved_qty_non_negative",
        ),
        CheckConstraint(
            "pickup_end > pickup_start",
            name="ck_food_listings_pickup_window_valid",
        ),
        CheckConstraint(
            "status IN ('draft', 'active', 'sold_out', 'expired', 'cancelled')",
            name="ck_food_listings_status",
        ),
        Index("ix_food_listings_producer_status", "producer_id", "status"),
        Index("ix_food_listings_status_pickup_end", "status", "pickup_end"),
        Index("ix_food_listings_category", "category"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    producer_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("producer_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    food_name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    discounted_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    # Remaining unreserved units available to consumers; decremented atomically on reservation.
    available_quantity: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    # Units currently reserved across active/redeemed orders.
    reserved_quantity: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default="0",
    )
    quantity_unit: Mapped[str] = mapped_column(String(32), nullable=False, default="box")
    unit_weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    carbon_factor_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expiry_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pickup_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pickup_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="draft",
        server_default="draft",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    producer: Mapped[ProducerProfile] = relationship(
        "ProducerProfile",
        back_populates="food_listings",
    )
    reservations: Mapped[list[Reservation]] = relationship(
        "Reservation",
        back_populates="listing",
    )
