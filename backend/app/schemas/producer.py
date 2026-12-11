"""Pydantic request and response schemas for EcoBite Producer listings, reservations, and analytics."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.services.carbon_factors import get_emission_factor
from app.schemas.carbon import CarbonMonthlyImpactItem

FoodCategory = Literal[
    "bakery",
    "fruits",
    "vegetables",
    "cooked_meals",
    "dairy",
    "grocery",
    "other",
]

ListingStatus = Literal["draft", "active", "sold_out", "expired", "cancelled"]
ListingFilter = Literal["all", "active", "reserved", "expired", "sold_out", "draft"]

CATEGORY_LABELS: dict[str, str] = {
    "bakery": "Bakery products",
    "fruits": "Fruits",
    "vegetables": "Vegetables",
    "cooked_meals": "Cooked meals",
    "dairy": "Dairy products",
    "grocery": "Grocery products",
    "other": "Other surplus food",
}

_CATEGORY_ALIASES: dict[str, str] = {
    "bakery": "bakery",
    "bakery products": "bakery",
    "fruits": "fruits",
    "vegetables": "vegetables",
    "cooked meals": "cooked_meals",
    "cooked_meals": "cooked_meals",
    "dairy": "dairy",
    "dairy products": "dairy",
    "grocery": "grocery",
    "grocery products": "grocery",
    "other": "other",
    "other surplus food": "other",
}


def _normalize_category(value: str) -> str:
    cleaned = value.strip().lower()
    mapped = _CATEGORY_ALIASES.get(cleaned)
    if mapped is None:
        raise ValueError(
            "Invalid food category. Choose from: bakery, fruits, vegetables, cooked_meals, dairy, grocery, other."
        )
    return mapped


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _validate_image_url(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if not (
        cleaned.startswith("https://")
        or cleaned.startswith("http://")
        or cleaned.startswith("/uploads/")
    ):
        raise ValueError("Image URL must be an http(s) URL or uploaded media path.")
    return cleaned


class FoodListingCreateRequest(BaseModel):
    """Payload to create an active or draft surplus food listing."""

    model_config = ConfigDict(extra="forbid")

    food_name: str = Field(..., min_length=2, max_length=180)
    category: str
    description: str | None = Field(default=None, max_length=2000)
    image_url: str | None = None
    original_price: Decimal = Field(..., ge=Decimal("0.00"))
    discounted_price: Decimal = Field(..., ge=Decimal("0.00"))
    available_quantity: Decimal = Field(..., ge=Decimal("0.00"))
    quantity_unit: str = Field(..., min_length=1, max_length=32)
    unit_weight_kg: Decimal | None = Field(default=None, gt=Decimal("0"))
    carbon_factor_key: str | None = None
    expiry_datetime: datetime
    pickup_start: datetime
    pickup_end: datetime
    status: Literal["active", "draft"] = "active"

    @field_validator("food_name", "quantity_unit")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_optional_desc(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        return _normalize_category(value)

    @field_validator("image_url")
    @classmethod
    def validate_image(cls, value: str | None) -> str | None:
        return _validate_image_url(value)

    @field_validator("carbon_factor_key")
    @classmethod
    def validate_carbon_factor(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if get_emission_factor(cleaned) is None:
            raise ValueError("Choose a food type from the documented emission-factor list.")
        return cleaned

    @field_validator("expiry_datetime", "pickup_start", "pickup_end")
    @classmethod
    def normalize_dt(cls, value: datetime) -> datetime:
        return _ensure_utc(value)

    @model_validator(mode="after")
    def validate_business_rules(self) -> FoodListingCreateRequest:
        if self.discounted_price > self.original_price:
            raise ValueError("Discounted price cannot exceed the original price.")
        if self.pickup_end <= self.pickup_start:
            raise ValueError("Pickup end time must be after pickup start time.")
        if self.pickup_end > self.expiry_datetime:
            raise ValueError("Pickup window cannot end after the food expiry date and time.")

        now = datetime.now(timezone.utc)
        if self.status == "active":
            if self.available_quantity <= Decimal("0.00"):
                raise ValueError("Available quantity must be greater than zero to publish.")
            if self.expiry_datetime <= now:
                raise ValueError("Cannot publish an expired food listing.")
            if self.pickup_end <= now:
                raise ValueError("Pickup end time must be in the future to publish.")
        return self


class AIDraftListingRequest(BaseModel):
    """Payload to generate a draft food listing from an uploaded surplus food image."""

    model_config = ConfigDict(extra="forbid")

    image_url: str
    food_name: str | None = Field(default=None, max_length=180)
    category: str | None = None
    description: str | None = Field(default=None, max_length=2000)
    original_price: Decimal = Field(default=Decimal("250.00"), ge=Decimal("0.00"))
    discounted_price: Decimal = Field(default=Decimal("125.00"), ge=Decimal("0.00"))
    available_quantity: Decimal = Field(default=Decimal("3.00"), ge=Decimal("0.01"))
    quantity_unit: str = Field(default="box", min_length=1, max_length=32)
    unit_weight_kg: Decimal | None = Field(default=None, gt=Decimal("0"))
    carbon_factor_key: str | None = None
    expiry_datetime: datetime | None = None
    pickup_start: datetime | None = None
    pickup_end: datetime | None = None

    @field_validator("image_url")
    @classmethod
    def validate_required_image(cls, value: str) -> str:
        validated = _validate_image_url(value)
        if not validated:
            raise ValueError("An uploaded image URL is required to generate an AI draft.")
        return validated

    @field_validator("category")
    @classmethod
    def validate_optional_category(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return _normalize_category(value)

    @field_validator("carbon_factor_key")
    @classmethod
    def validate_carbon_factor(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if get_emission_factor(cleaned) is None:
            raise ValueError("Choose a food type from the documented emission-factor list.")
        return cleaned

    @field_validator("expiry_datetime", "pickup_start", "pickup_end")
    @classmethod
    def normalize_optional_dt(cls, value: datetime | None) -> datetime | None:
        return _ensure_utc(value) if value is not None else None

    @model_validator(mode="after")
    def validate_prices(self) -> AIDraftListingRequest:
        if self.discounted_price > self.original_price:
            raise ValueError("Discounted price cannot exceed the original price.")
        return self


class FoodListingUpdateRequest(BaseModel):
    """Partial update payload for editing a producer's surplus food listing."""

    model_config = ConfigDict(extra="forbid")

    food_name: str | None = Field(default=None, min_length=2, max_length=180)
    category: str | None = None
    description: str | None = Field(default=None, max_length=2000)
    image_url: str | None = None
    original_price: Decimal | None = Field(default=None, ge=Decimal("0.00"))
    discounted_price: Decimal | None = Field(default=None, ge=Decimal("0.00"))
    available_quantity: Decimal | None = Field(default=None, ge=Decimal("0.00"))
    quantity_unit: str | None = Field(default=None, min_length=1, max_length=32)
    unit_weight_kg: Decimal | None = Field(default=None, gt=Decimal("0"))
    carbon_factor_key: str | None = None
    expiry_datetime: datetime | None = None
    pickup_start: datetime | None = None
    pickup_end: datetime | None = None
    status: Literal["draft", "active", "cancelled"] | None = None

    @field_validator("food_name", "quantity_unit")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_category(value)

    @field_validator("image_url")
    @classmethod
    def validate_image(cls, value: str | None) -> str | None:
        return _validate_image_url(value)

    @field_validator("carbon_factor_key")
    @classmethod
    def validate_carbon_factor(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if get_emission_factor(cleaned) is None:
            raise ValueError("Choose a food type from the documented emission-factor list.")
        return cleaned

    @field_validator("expiry_datetime", "pickup_start", "pickup_end")
    @classmethod
    def normalize_dt(cls, value: datetime | None) -> datetime | None:
        return _ensure_utc(value) if value is not None else None


class FoodListingResponse(BaseModel):
    """Serialized surplus food listing returned to the producer dashboard."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    producer_id: int
    food_name: str
    category: str
    category_label: str
    description: str | None
    image_url: str | None
    original_price: Decimal
    discounted_price: Decimal
    discount_percent: int
    available_quantity: Decimal
    reserved_quantity: Decimal
    quantity_unit: str
    unit_weight_kg: Decimal | None
    carbon_factor_key: str | None
    expiry_datetime: datetime
    pickup_start: datetime
    pickup_end: datetime
    status: str
    is_expired: bool
    active_reservations_count: int = 0
    created_at: datetime


class ProducerListingsResponse(BaseModel):
    """List of producer listings paired with status bucket counts."""

    listings: list[FoodListingResponse]
    counts: dict[str, int]


class ImageUploadResponse(BaseModel):
    """Response returned after uploading a surplus food image."""

    image_url: str
    storage_backend: str


class ProducerReservationItem(BaseModel):
    """Producer-scoped view of a consumer reservation."""

    id: int
    listing_id: int
    food_name: str
    category: str
    consumer_name: str
    consumer_email: str
    consumer_phone: str | None
    quantity: Decimal
    quantity_unit: str
    total_amount: Decimal
    reservation_status: str
    payment_status: str | None
    pickup_token_status: str | None
    pickup_start: datetime
    pickup_end: datetime
    created_at: datetime


class PickupVerifyRequest(BaseModel):
    """Request to verify and redeem a consumer pickup token."""

    model_config = ConfigDict(extra="forbid")

    pickup_code: str = Field(..., min_length=4, max_length=256)


class PickupTokenVerifyRequest(BaseModel):
    """Request body for camera-scanned random pickup token verification."""

    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=32, max_length=128)


class PickupVerifyResponse(BaseModel):
    """Confirmation payload returned after verifying a pickup."""

    reservation_id: int
    food_name: str
    consumer_name: str
    quantity: Decimal
    quantity_unit: str
    total_amount: Decimal
    estimated_co2e_kg: Decimal | None
    impact_estimate_status: str
    redeemed_at: datetime
    reservation_status: str
    message: str


class ProducerNotificationResponse(BaseModel):
    """Serialized producer notification."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    message: str
    read_status: bool
    created_at: datetime


class ProducerOverviewResponse(BaseModel):
    """Aggregated overview metrics for the Producer dashboard."""

    verification_status: str
    business_name: str
    business_type: str
    address: str
    active_listings: int
    draft_listings: int
    reserved_listings: int
    sold_out_listings: int
    expired_listings: int
    total_reservations: int
    pending_pickups: int
    redeemed_pickups: int
    recovered_revenue: Decimal
    estimated_co2e_kg: Decimal
    unread_notifications: int


class CategoryBreakdownItem(BaseModel):
    """Per-category sales & carbon impact summary."""

    category: str
    category_label: str
    listings_count: int
    units_rescued: Decimal
    revenue: Decimal
    estimated_co2e_kg: Decimal


class ProducerAnalyticsResponse(BaseModel):
    """Sales analytics and environmental impact metrics derived from database records."""

    total_revenue: Decimal
    redeemed_revenue: Decimal
    pending_revenue: Decimal
    total_orders: int
    confirmed_orders: int
    redeemed_orders: int
    cancelled_orders: int
    average_discount_percent: float
    total_units_rescued: Decimal
    estimated_food_weight_kg: Decimal
    emission_factor_kg_co2e_per_kg: Decimal | None
    emission_factor_source: str
    emission_factor_version: str
    estimation_basis: str
    data_mode: str
    impact_estimate_count: int
    impact_unavailable_count: int
    total_co2e_avoided_kg: Decimal
    categories: list[CategoryBreakdownItem]
    monthly_impact: list[CarbonMonthlyImpactItem]
