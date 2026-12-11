"""Carbon impact, favourites, and user notification ORM models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import utcnow

if TYPE_CHECKING:
    from app.models.order import Reservation
    from app.models.user import ConsumerProfile, ProducerProfile, User


class CarbonImpactRecord(Base):
    """Audit-tracked CO2e diversion estimate per rescued reservation."""

    __tablename__ = "carbon_impact_records"
    __table_args__ = (
        UniqueConstraint("reservation_id", name="uq_carbon_impact_reservation_id"),
        CheckConstraint("rescued_quantity > 0", name="ck_carbon_rescued_qty_positive"),
        CheckConstraint("emission_factor >= 0", name="ck_carbon_emission_factor_non_negative"),
        CheckConstraint("estimated_co2e >= 0", name="ck_carbon_estimated_co2e_non_negative"),
        Index("ix_carbon_impact_category_date", "food_category", "calculation_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reservation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reservations.id", ondelete="CASCADE"),
        nullable=False,
    )
    food_category: Mapped[str] = mapped_column(String(64), nullable=False)
    rescued_quantity: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    quantity_unit: Mapped[str] = mapped_column(String(32), nullable=False)
    source_quantity: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    source_quantity_unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    food_factor_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    emission_factor: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    emission_factor_source: Mapped[str] = mapped_column(String(255), nullable=False)
    emission_factor_version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    emission_factor_unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    estimation_basis: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_co2e: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    calculation_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    reservation: Mapped[Reservation] = relationship(
        "Reservation",
        back_populates="carbon_impact_record",
    )


class Favourite(Base):
    """Consumer bookmark linking a consumer profile to a favourite producer."""

    __tablename__ = "favourites"
    __table_args__ = (
        UniqueConstraint("consumer_id", "producer_id", name="uq_favourites_consumer_producer"),
        Index("ix_favourites_consumer_id", "consumer_id"),
        Index("ix_favourites_producer_id", "producer_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    consumer_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("consumer_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    producer_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("producer_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )

    consumer: Mapped[ConsumerProfile] = relationship("ConsumerProfile", back_populates="favourites")
    producer: Mapped[ProducerProfile] = relationship(
        "ProducerProfile",
        back_populates="favourited_by",
    )


class Notification(Base):
    """In-app notification message addressed to a user."""

    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint("length(trim(message)) > 0", name="ck_notifications_message_non_empty"),
        Index("ix_notifications_user_read_created", "user_id", "read_status", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    read_status: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=sa.false(),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    user: Mapped[User] = relationship("User", back_populates="notifications")
