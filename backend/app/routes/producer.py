"""Producer portal routes: listings, cloud image uploads, AI draft approval, reservations, pickup verification, analytics, and notifications."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_producer
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.producer import (
    AIDraftListingRequest,
    FoodListingCreateRequest,
    FoodListingResponse,
    FoodListingUpdateRequest,
    ImageUploadResponse,
    ListingFilter,
    PickupVerifyRequest,
    PickupVerifyResponse,
    ProducerAnalyticsResponse,
    ProducerListingsResponse,
    ProducerNotificationResponse,
    ProducerOverviewResponse,
    ProducerReservationItem,
)
from app.services import producer_service
from app.services.storage_service import save_food_image

router = APIRouter(prefix="/producer", tags=["Producer Portal"])


@router.get(
    "/overview",
    response_model=ProducerOverviewResponse,
    summary="Get producer dashboard overview metrics",
)
def get_producer_overview_route(
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> ProducerOverviewResponse:
    """Return real database counts, revenue, CO2e impact, and unread notification count."""
    return producer_service.get_producer_overview(db, current_user)


@router.post(
    "/uploads/image",
    response_model=ImageUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a surplus food image to cloud/media storage",
)
async def upload_food_image_route(
    file: UploadFile = File(...),
    _current_user: User = Depends(require_producer),
) -> ImageUploadResponse:
    """Upload a food listing image and return its stored public URL."""
    image_url, backend_name = await save_food_image(file)
    return ImageUploadResponse(image_url=image_url, storage_backend=backend_name)


@router.get(
    "/listings",
    response_model=ProducerListingsResponse,
    summary="List producer food listings with status filtering",
)
def list_producer_listings_route(
    status_filter: ListingFilter = Query(default="all"),
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> ProducerListingsResponse:
    """Return producer listings filtered by active, reserved, expired, sold_out, draft, or all."""
    return producer_service.list_producer_listings(db, current_user, status_filter=status_filter)


@router.post(
    "/listings",
    response_model=FoodListingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new surplus food listing",
)
def create_food_listing_route(
    payload: FoodListingCreateRequest,
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> FoodListingResponse:
    """Create a validated surplus food listing (active or draft)."""
    return producer_service.create_food_listing(db, current_user, payload)


@router.post(
    "/listings/ai-draft",
    response_model=FoodListingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate an AI-assisted draft food listing for producer review",
)
def create_ai_draft_route(
    payload: AIDraftListingRequest,
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> FoodListingResponse:
    """Create a draft listing from an uploaded photo awaiting mandatory producer approval."""
    return producer_service.create_ai_draft_listing(db, current_user, payload)


@router.patch(
    "/listings/{listing_id}",
    response_model=FoodListingResponse,
    summary="Edit an existing food listing or update inventory",
)
def update_food_listing_route(
    listing_id: int,
    payload: FoodListingUpdateRequest,
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> FoodListingResponse:
    """Update listing details, prices, inventory, or pickup window."""
    return producer_service.update_food_listing(db, current_user, listing_id, payload)


@router.post(
    "/listings/{listing_id}/approve",
    response_model=FoodListingResponse,
    summary="Approve and publish a draft listing",
)
def approve_draft_listing_route(
    listing_id: int,
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> FoodListingResponse:
    """Approve an AI-generated or saved draft listing and make it active."""
    return producer_service.approve_draft_listing(db, current_user, listing_id)


@router.delete(
    "/listings/{listing_id}",
    response_model=MessageResponse,
    summary="Delete a food listing with no reservations",
)
def delete_food_listing_route(
    listing_id: int,
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete a food listing owned by the authenticated producer."""
    producer_service.delete_food_listing(db, current_user, listing_id)
    return MessageResponse(message="Food listing deleted successfully.")


@router.get(
    "/reservations",
    response_model=list[ProducerReservationItem],
    summary="List reservations for the producer's listings",
)
def list_producer_reservations_route(
    status_filter: str = Query(default="all"),
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> list[ProducerReservationItem]:
    """Return all consumer reservations for this producer's store."""
    return producer_service.list_producer_reservations(db, current_user, status_filter=status_filter)


@router.post(
    "/pickup/verify",
    response_model=PickupVerifyResponse,
    summary="Verify a pickup code or reservation ID and mark it redeemed",
)
def verify_pickup_route(
    payload: PickupVerifyRequest,
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> PickupVerifyResponse:
    """Verify a consumer pickup token or reservation ID at pickup time."""
    return producer_service.verify_producer_pickup(db, current_user, payload)


@router.get(
    "/analytics",
    response_model=ProducerAnalyticsResponse,
    summary="Get sales analytics and environmental CO2e impact",
)
def get_producer_analytics_route(
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> ProducerAnalyticsResponse:
    """Return sales revenue, order breakdown, and carbon diversion metrics."""
    return producer_service.get_producer_analytics(db, current_user)


@router.get(
    "/notifications",
    response_model=list[ProducerNotificationResponse],
    summary="List producer notifications",
)
def list_producer_notifications_route(
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> list[ProducerNotificationResponse]:
    """Return reservation and operational notifications for the producer."""
    return producer_service.list_producer_notifications(db, current_user)


@router.patch(
    "/notifications/{notification_id}/read",
    response_model=ProducerNotificationResponse,
    summary="Mark a producer notification as read",
)
def mark_notification_read_route(
    notification_id: int,
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> ProducerNotificationResponse:
    """Mark a single notification as read."""
    return producer_service.mark_notification_read(db, current_user, notification_id)


@router.post(
    "/notifications/read-all",
    response_model=MessageResponse,
    summary="Mark all producer notifications as read",
)
def mark_all_notifications_read_route(
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Mark all unread producer notifications as read."""
    count = producer_service.mark_all_notifications_read(db, current_user)
    return MessageResponse(message=f"Marked {count} notification(s) as read.")
