"""Role-protected dashboard and administrative authorization routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin, require_consumer, require_producer
from app.models.listing import FoodListing
from app.models.user import User
from app.schemas.auth import (
    AdminCreateRequest,
    ProducerProfileResponse,
    ProducerVerificationUpdateRequest,
    UserResponse,
)
from app.services import admin_service, auth_service

router = APIRouter(tags=["Role Portals"])


@router.get(
    "/consumer/dashboard",
    summary="Consumer portal overview (Consumer role required)",
)
def get_consumer_dashboard(
    current_user: User = Depends(require_consumer),
    db: Session = Depends(get_db),
) -> dict:
    """Return consumer-scoped summary metadata for the Consumer dashboard."""
    active_listings_count = db.scalar(
        select(func.count(FoodListing.id)).where(FoodListing.status == "active")
    ) or 0
    saved_locations = (
        current_user.consumer_profile.saved_locations
        if current_user.consumer_profile is not None
        else []
    )
    return {
        "role": current_user.role,
        "user": UserResponse.model_validate(current_user),
        "saved_locations_count": len(saved_locations),
        "active_deals_nearby_count": active_listings_count,
    }


@router.get(
    "/producer/dashboard",
    summary="Producer portal overview (Producer role required)",
)
def get_producer_dashboard(
    current_user: User = Depends(require_producer),
    db: Session = Depends(get_db),
) -> dict:
    """Return producer-scoped summary metadata for the Producer portal."""
    profile = current_user.producer_profile
    listings_count = 0
    if profile is not None:
        listings_count = (
            db.scalar(
                select(func.count(FoodListing.id)).where(FoodListing.producer_id == profile.id)
            )
            or 0
        )

    return {
        "role": current_user.role,
        "user": UserResponse.model_validate(current_user),
        "verification_status": profile.verification_status if profile else "pending",
        "listings_count": listings_count,
    }


@router.get(
    "/admin/dashboard",
    summary="Admin oversight overview (Admin role required)",
)
def get_admin_dashboard(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """Return real marketplace totals and audited environmental impact for admins."""
    return {
        "role": current_user.role,
        "user": UserResponse.model_validate(current_user),
        **admin_service.get_admin_dashboard(db),
    }


@router.post(
    "/admin/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Provision a new Admin account (Admin role required)",
)
def create_admin_user_route(
    payload: AdminCreateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Create a new administrator account via authenticated admin authorization."""
    created = auth_service.create_admin_user(db, payload, audit_actor=_admin)
    return UserResponse.model_validate(created)


@router.patch(
    "/admin/producers/{producer_id}/verification",
    response_model=ProducerProfileResponse,
    summary="Update producer verification status (Admin role required)",
)
def update_producer_verification_route(
    producer_id: int,
    payload: ProducerVerificationUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ProducerProfileResponse:
    """Approve, reject, suspend, or reset a producer's verification status."""
    return admin_service.update_producer_verification(
        db,
        _admin,
        producer_id,
        payload.verification_status,
    )
