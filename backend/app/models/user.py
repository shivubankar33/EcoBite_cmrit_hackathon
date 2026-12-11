"""User, producer profile, consumer profile, and NGO ORM models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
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
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.core.database import Base
from app.models.base import utcnow

if TYPE_CHECKING:
    from app.models.impact import Favourite, Notification
    from app.models.listing import FoodListing
    from app.models.order import Reservation


class User(Base):
    """Core user account for consumers, food producers, NGOs, and admins."""

    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        CheckConstraint(
            "role IN ('consumer', 'producer', 'admin', 'ngo')",
            name="ck_users_role",
        ),
        CheckConstraint("length(trim(email)) > 0", name="ck_users_email_non_empty"),
        CheckConstraint("length(trim(name)) > 0", name="ck_users_name_non_empty"),
        Index("ix_users_email_lower", text("lower(email)"), unique=True),
        Index("ix_users_role", "role"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="consumer")
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true(),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    producer_profile: Mapped[ProducerProfile | None] = relationship(
        "ProducerProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    consumer_profile: Mapped[ConsumerProfile | None] = relationship(
        "ConsumerProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    notifications: Mapped[list[Notification]] = relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    @validates("email")
    def normalize_email(self, _key: str, value: str) -> str:
        """Normalize email addresses to lowercase to prevent case-only duplicates."""
        return value.strip().lower()


class ProducerProfile(Base):
    """Food business profile linked one-to-one with a producer user."""

    __tablename__ = "producer_profiles"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_producer_profiles_user_id"),
        CheckConstraint(
            "business_type IN ('bakery', 'cafe', 'restaurant', 'grocery', 'supermarket', 'other')",
            name="ck_producer_profiles_business_type",
        ),
        CheckConstraint(
            "verification_status IN ('pending', 'verified', 'rejected', 'suspended')",
            name="ck_producer_profiles_verification_status",
        ),
        CheckConstraint("latitude >= -90 AND latitude <= 90", name="ck_producer_latitude_range"),
        CheckConstraint("longitude >= -180 AND longitude <= 180", name="ck_producer_longitude_range"),
        Index("ix_producer_profiles_verification_status", "verification_status"),
        Index("ix_producer_profiles_coords", "latitude", "longitude"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    business_name: Mapped[str] = mapped_column(String(180), nullable=False)
    business_type: Mapped[str] = mapped_column(String(64), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    user: Mapped[User] = relationship("User", back_populates="producer_profile")
    food_listings: Mapped[list[FoodListing]] = relationship(
        "FoodListing",
        back_populates="producer",
        cascade="all, delete-orphan",
    )
    favourited_by: Mapped[list[Favourite]] = relationship(
        "Favourite",
        back_populates="producer",
        cascade="all, delete-orphan",
    )


class ConsumerProfile(Base):
    """Consumer preferences and saved pickup locations linked one-to-one with a user."""

    __tablename__ = "consumer_profiles"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_consumer_profiles_user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    saved_locations: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"),
        nullable=False,
        default=list,
    )

    user: Mapped[User] = relationship("User", back_populates="consumer_profile")
    reservations: Mapped[list[Reservation]] = relationship(
        "Reservation",
        back_populates="consumer",
    )
    favourites: Mapped[list[Favourite]] = relationship(
        "Favourite",
        back_populates="consumer",
        cascade="all, delete-orphan",
    )


class NGO(Base):
    """Verified non-governmental or community food distribution organization."""

    __tablename__ = "ngos"
    __table_args__ = (
        UniqueConstraint("organization_name", name="uq_ngos_organization_name"),
        CheckConstraint(
            "verification_status IN ('pending', 'verified', 'rejected', 'suspended')",
            name="ck_ngos_verification_status",
        ),
        Index("ix_ngos_verification_status", "verification_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    organization_name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact: Mapped[str] = mapped_column(String(120), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="pending",
        server_default="pending",
    )
