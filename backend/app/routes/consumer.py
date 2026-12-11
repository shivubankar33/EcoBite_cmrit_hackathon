"""Consumer Marketplace routes: discovery, filters, details, atomic reservations, QR tickets, favourites, and carbon savings."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_consumer
from app.models.user import User
from app.schemas.consumer import (
    ConsumerCarbonSavingsResponse,
    ConsumerCategorySummary,
    ConsumerFavouriteProducerItem,
    ConsumerFavouriteToggleResponse,
    ConsumerHomeResponse,
    ConsumerListingItem,
    ConsumerListingsResponse,
    ConsumerOrderItem,
    ConsumerPickupTicketResponse,
    ConsumerReservationCreateRequest,
    ListingSortOrder,
    PickupAvailability,
    ReservationFilter,
)
from app.schemas.admin import CreateListingReportRequest, CreateListingReportResponse
from app.services import consumer_service

router = APIRouter(prefix="/consumer", tags=["Consumer Marketplace"])


@router.get(
    "/home",
    response_model=ConsumerHomeResponse,
    summary="Get Consumer Home overview with nearby, latest, and discounted listings",
)
def get_consumer_home_route(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> ConsumerHomeResponse:
    """Return personalized Consumer Home sections sourced directly from database records."""
    return consumer_service.get_consumer_home(db, current_user, lat=lat, lng=lng)


@router.get(
    "/listings",
    response_model=ConsumerListingsResponse,
    summary="Explore and filter valid available surplus food listings",
)
def list_consumer_listings_route(
    q: str = Query(default="", max_length=120),
    category: str = Query(default="all", max_length=64),
    max_price: Decimal | None = Query(default=None, ge=Decimal("0.00")),
    min_discount: int | None = Query(default=None, ge=0, le=100),
    max_distance_km: float | None = Query(default=None, gt=0),
    pickup_availability: PickupAvailability = Query(default="all"),
    sort: ListingSortOrder = Query(default="latest"),
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> ConsumerListingsResponse:
    """Search and filter valid active food listings by name, category, price, discount, distance, and pickup window."""
    return consumer_service.list_consumer_marketplace_listings(
        db,
        current_user,
        q=q,
        category=category,
        max_price=max_price,
        min_discount=min_discount,
        max_distance_km=max_distance_km,
        pickup_availability=pickup_availability,
        sort=sort,
        lat=lat,
        lng=lng,
    )


@router.get(
    "/categories",
    response_model=list[ConsumerCategorySummary],
    summary="Get all food categories with live available listing counts",
)
def get_consumer_categories_route(
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> list[ConsumerCategorySummary]:
    """Return all EcoBite food categories with counts of valid active listings."""
    return consumer_service.get_consumer_categories(db, current_user)


@router.get(
    "/listings/{listing_id}",
    response_model=ConsumerListingItem,
    summary="Get detailed information for a specific surplus food listing",
)
def get_consumer_listing_detail_route(
    listing_id: int,
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> ConsumerListingItem:
    """Return complete food listing, producer, pickup, location, and CO2e estimate details."""
    return consumer_service.get_consumer_listing_detail(
        db, current_user, listing_id, lat=lat, lng=lng
    )


@router.post(
    "/listings/{listing_id}/report",
    response_model=CreateListingReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Report a food listing for admin review",
)
def report_consumer_listing_route(
    listing_id: int,
    payload: CreateListingReportRequest,
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> CreateListingReportResponse:
    return consumer_service.report_consumer_listing(db, current_user, listing_id, payload)


@router.post(
    "/reservations",
    response_model=ConsumerOrderItem,
    status_code=status.HTTP_201_CREATED,
    summary="Reserve quantity, simulate a demo payment, and issue a QR pickup ticket on success",
)
def create_consumer_reservation_route(
    payload: ConsumerReservationCreateRequest,
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> ConsumerOrderItem:
    """Simulate an allowed demo payment and confirm the reservation only when it succeeds."""
    return consumer_service.create_consumer_reservation(db, current_user, payload)


@router.get(
    "/reservations",
    response_model=list[ConsumerOrderItem],
    summary="List the authenticated consumer's reservations and orders",
)
def list_consumer_reservations_route(
    status_filter: ReservationFilter = Query(default="all"),
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> list[ConsumerOrderItem]:
    """Return consumer orders filtered by status."""
    return consumer_service.list_consumer_orders(db, current_user, status_filter=status_filter)


@router.post(
    "/reservations/{reservation_id}/cancel",
    response_model=ConsumerOrderItem,
    summary="Cancel an active reservation and restore listing inventory atomically",
)
def cancel_consumer_reservation_route(
    reservation_id: int,
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> ConsumerOrderItem:
    """Cancel a pending/confirmed reservation and restore food listing inventory."""
    return consumer_service.cancel_consumer_reservation(db, current_user, reservation_id)


@router.post(
    "/tickets/{reservation_id}/issue",
    response_model=ConsumerPickupTicketResponse,
    summary="Issue a fresh hashed QR pickup token for an owned paid reservation",
)
def issue_consumer_pickup_ticket_route(
    reservation_id: int,
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> ConsumerPickupTicketResponse:
    """Issue a one-time random pickup token for an owned, paid reservation."""
    return consumer_service.get_consumer_pickup_ticket(db, current_user, reservation_id)


@router.get(
    "/favourites",
    response_model=list[ConsumerFavouriteProducerItem],
    summary="List the consumer's favourite local food producers",
)
def list_consumer_favourites_route(
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> list[ConsumerFavouriteProducerItem]:
    """Return favourite producer businesses and their live listing counts."""
    return consumer_service.list_consumer_favourites(db, current_user)


@router.post(
    "/favourites/{producer_id}",
    response_model=ConsumerFavouriteToggleResponse,
    summary="Toggle a food producer in the consumer's favourites",
)
def toggle_consumer_favourite_route(
    producer_id: int,
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> ConsumerFavouriteToggleResponse:
    """Add or remove a producer from the consumer's favourites list."""
    return consumer_service.toggle_consumer_favourite(db, current_user, producer_id)


@router.delete(
    "/favourites/{producer_id}",
    response_model=ConsumerFavouriteToggleResponse,
    summary="Remove a food producer from the consumer's favourites",
)
def remove_consumer_favourite_route(
    producer_id: int,
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> ConsumerFavouriteToggleResponse:
    """Remove a producer from the consumer's favourites list."""
    return consumer_service.toggle_consumer_favourite(
        db, current_user, producer_id, force_remove=True
    )


@router.get(
    "/carbon-impact",
    response_model=ConsumerCarbonSavingsResponse,
    summary="Get cumulative CO2e savings and category breakdown for the consumer",
)
def get_consumer_carbon_savings_route(
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> ConsumerCarbonSavingsResponse:
    """Compute cumulative CO2e avoided and money saved from rescued orders."""
    return consumer_service.get_consumer_carbon_savings(db, current_user)
