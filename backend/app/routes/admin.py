"""Administrator-only marketplace management endpoints."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin
from app.models.user import User
from app.schemas.admin import (
    AdminAuditLogsResponse,
    AdminListingItem,
    AdminListingStatus,
    AdminListingsResponse,
    AdminNGOCreateRequest,
    AdminNGOItem,
    AdminNGOUpdateRequest,
    AdminNGOVerificationRequest,
    AdminProducerItem,
    AdminReportsResponse,
    AdminReservationsResponse,
    AdminUserStatusRequest,
    AdminUsersResponse,
    ModerateListingReportRequest,
    ListingReportResponse,
)
from app.schemas.auth import UserRole
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Admin Management"])


@router.get("/users", response_model=AdminUsersResponse)
def list_admin_users_route(
    q: str | None = Query(default=None, max_length=120),
    role: UserRole | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminUsersResponse:
    return admin_service.list_admin_users(
        db,
        query=q,
        role=role,
        is_active=is_active,
        offset=offset,
        limit=limit,
    )


@router.patch("/users/{user_id}/status")
def update_user_status_route(
    user_id: int,
    payload: AdminUserStatusRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return admin_service.update_user_status(db, admin, user_id, payload)


@router.get("/producers", response_model=list[AdminProducerItem])
def list_admin_producers_route(
    q: str | None = Query(default=None, max_length=120),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminProducerItem]:
    return admin_service.list_admin_producers(db, query=q)


@router.get("/producers/{producer_id}/listings", response_model=AdminListingsResponse)
def list_producer_listings_route(
    producer_id: int,
    status_filter: AdminListingStatus = Query(default="all"),
    q: str | None = Query(default=None, max_length=120),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminListingsResponse:
    return admin_service.list_admin_listings(
        db,
        status_filter=status_filter,
        query=q,
        producer_id=producer_id,
    )


@router.get("/listings", response_model=AdminListingsResponse)
def list_admin_listings_route(
    status_filter: AdminListingStatus = Query(default="all"),
    q: str | None = Query(default=None, max_length=120),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminListingsResponse:
    return admin_service.list_admin_listings(db, status_filter=status_filter, query=q)


@router.post(
    "/listings/{listing_id}/remove",
    response_model=AdminListingItem,
)
def remove_admin_listing_route(
    listing_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return admin_service.remove_admin_listing(db, admin, listing_id)


@router.get("/reports", response_model=AdminReportsResponse)
def list_admin_reports_route(
    status_filter: Literal["open", "reviewed", "dismissed", "removed", "all"] = Query(
        default="open"
    ),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminReportsResponse:
    return admin_service.list_listing_reports(db, status_filter=status_filter)


@router.patch("/reports/{report_id}", response_model=ListingReportResponse)
def moderate_listing_report_route(
    report_id: int,
    payload: ModerateListingReportRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ListingReportResponse:
    return admin_service.moderate_listing_report(db, admin, report_id, payload)


@router.get("/reservations", response_model=AdminReservationsResponse)
def list_admin_reservations_route(
    reservation_status: Literal["pending", "confirmed", "redeemed", "cancelled", "expired"] | None = Query(
        default=None
    ),
    payment_status: Literal["pending", "created", "authorized", "captured", "failed", "refunded"] | None = Query(
        default=None
    ),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminReservationsResponse:
    return admin_service.list_admin_reservations(
        db,
        reservation_status=reservation_status,
        payment_status=payment_status,
        offset=offset,
        limit=limit,
    )


@router.get("/ngos", response_model=list[AdminNGOItem])
def list_admin_ngos_route(
    q: str | None = Query(default=None, max_length=120),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminNGOItem]:
    return admin_service.list_ngos(db, query=q)


@router.post(
    "/ngos",
    response_model=AdminNGOItem,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_ngo_route(
    payload: AdminNGOCreateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminNGOItem:
    return admin_service.create_ngo(db, admin, payload)


@router.patch("/ngos/{ngo_id}", response_model=AdminNGOItem)
def update_admin_ngo_route(
    ngo_id: int,
    payload: AdminNGOUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminNGOItem:
    return admin_service.update_ngo(db, admin, ngo_id, payload)


@router.patch("/ngos/{ngo_id}/verification", response_model=AdminNGOItem)
def update_admin_ngo_verification_route(
    ngo_id: int,
    payload: AdminNGOVerificationRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminNGOItem:
    return admin_service.update_ngo_verification(db, admin, ngo_id, payload)


@router.get("/audit-logs", response_model=AdminAuditLogsResponse)
def list_admin_audit_logs_route(
    limit: int = Query(default=50, ge=1, le=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminAuditLogsResponse:
    return admin_service.list_admin_audit_logs(db, limit=limit)
