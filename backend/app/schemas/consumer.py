"""Pydantic request and response schemas for EcoBite Consumer Marketplace."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.carbon import CarbonHistoryItem, CarbonMonthlyImpactItem

PickupAvailability = Literal["all", "now", "today", "upcoming"]
ListingSortOrder = Literal["latest", "discount", "price_asc", "distance"]
ReservationFilter = Literal["all", "active", "pending", "confirmed", "redeemed", "cancelled", "expired"]
DemoPaymentMethod = Literal["upi_demo", "card_demo"]


class ConsumerProducerSummary(BaseModel):
    """Public producer store details exposed to consumers."""

    id: int
    business_name: str
    business_type: str
    address: str
    latitude: Decimal
    longitude: Decimal
    verification_status: str
    is_favourited: bool = False


class ConsumerListingItem(BaseModel):
    """Available surplus food listing card / detail representation for consumers."""

    id: int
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
    expiry_datetime: datetime
    pickup_start: datetime
    pickup_end: datetime
    pickup_available_now: bool
    status: str
    is_available: bool
    distance_km: float | None = None
    estimated_co2e_per_unit_kg: Decimal | None
    carbon_factor_label: str | None = None
    estimation_basis: str | None = None
    existing_active_reservation_id: int | None = None
    created_at: datetime
    producer: ConsumerProducerSummary


class ConsumerCategorySummary(BaseModel):
    """Category directory item with real database listing counts and pricing."""

    category: str
    label: str
    active_listings_count: int
    max_discount_percent: int
    min_discounted_price: Decimal | None = None


class ConsumerListingsResponse(BaseModel):
    """Filtered list of valid, available listings plus applied location context."""

    listings: list[ConsumerListingItem]
    total: int
    categories: list[ConsumerCategorySummary]
    reference_location: dict | None = None


class ConsumerHomeResponse(BaseModel):
    """Aggregated Consumer Home dashboard payload."""

    nearby_listings: list[ConsumerListingItem]
    latest_listings: list[ConsumerListingItem]
    top_discount_listings: list[ConsumerListingItem]
    categories: list[ConsumerCategorySummary]
    saved_locations: list[dict]
    active_reservations_count: int
    total_co2e_saved_kg: Decimal
    total_meals_rescued: int


class ConsumerReservationCreateRequest(BaseModel):
    """Request to reserve a specific quantity of a surplus food listing."""

    model_config = ConfigDict(extra="forbid")

    listing_id: int = Field(..., ge=1)
    quantity: Decimal = Field(..., gt=Decimal("0.00"))
    payment_method: DemoPaymentMethod


class ConsumerOrderItem(BaseModel):
    """Consumer reservation / order record with store, payment, and ticket metadata."""

    id: int
    listing_id: int
    food_name: str
    category: str
    category_label: str
    image_url: str | None
    quantity: Decimal
    quantity_unit: str
    unit_price: Decimal
    total_amount: Decimal
    reservation_status: str
    pickup_token_status: str | None
    pickup_code: str | None = None
    pickup_start: datetime
    pickup_end: datetime
    expiry_datetime: datetime
    estimated_co2e_kg: Decimal | None
    created_at: datetime
    producer_id: int
    business_name: str
    business_address: str
    payment_status: str | None = None
    payment_method: DemoPaymentMethod | None = None
    transaction_id: str | None = None
    is_demo: bool = False


class ConsumerPickupTicketResponse(BaseModel):
    """QR pickup ticket payload for a confirmed or redeemed consumer reservation."""

    reservation_id: int
    food_name: str
    category: str
    quantity: Decimal
    quantity_unit: str
    total_amount: Decimal
    reservation_status: str
    ticket_status: str
    pickup_code: str | None
    qr_payload: str | None
    expires_at: datetime
    redeemed_at: datetime | None = None
    pickup_start: datetime
    pickup_end: datetime
    business_name: str
    business_address: str
    estimated_co2e_kg: Decimal | None


class ConsumerFavouriteProducerItem(BaseModel):
    """Favourite food business summary for a consumer."""

    producer_id: int
    business_name: str
    business_type: str
    address: str
    verification_status: str
    active_listings_count: int


class ConsumerFavouriteToggleResponse(BaseModel):
    """Result of adding or removing a producer from favourites."""

    producer_id: int
    is_favourited: bool
    message: str


class ConsumerCarbonCategoryItem(BaseModel):
    """Per-category consumer carbon savings breakdown."""

    category: str
    category_label: str
    orders_count: int
    units_rescued: Decimal
    rescued_weight_kg: Decimal
    estimated_co2e_kg: Decimal


class ConsumerCarbonSavingsResponse(BaseModel):
    """Consumer cumulative environmental impact summary computed from DB records."""

    total_co2e_saved_kg: Decimal
    redeemed_co2e_kg: Decimal
    pending_co2e_kg: Decimal
    total_food_weight_kg: Decimal
    total_units_rescued: Decimal
    total_orders: int
    completed_pickups: int
    total_money_saved: Decimal
    emission_factor_kg_co2e_per_kg: Decimal | None
    emission_factor_source: str
    emission_factor_version: str
    estimation_basis: str
    data_mode: str
    impact_estimate_count: int
    impact_unavailable_count: int
    categories: list[ConsumerCarbonCategoryItem]
    monthly_impact: list[CarbonMonthlyImpactItem]
    history: list[CarbonHistoryItem]
