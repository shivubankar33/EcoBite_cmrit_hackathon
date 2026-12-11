"""Database-backed administration, moderation, analytics, and audit operations."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.admin import AdminAuditLog, ListingReport
from app.models.listing import FoodListing
from app.models.order import Payment, Reservation
from app.models.user import ConsumerProfile, NGO, ProducerProfile, User
from app.schemas.admin import (
    AdminAuditLogItem,
    AdminAuditLogsResponse,
    AdminListingItem,
    AdminListingsResponse,
    AdminNGOCreateRequest,
    AdminNGOItem,
    AdminNGOUpdateRequest,
    AdminNGOVerificationRequest,
    AdminProducerItem,
    AdminReportsResponse,
    AdminReservationItem,
    AdminReservationsResponse,
    AdminUserItem,
    AdminUserStatusRequest,
    AdminUsersResponse,
    AdminListingStatus,
    ModerateListingReportRequest,
    ListingReportResponse,
)
from app.schemas.auth import ProducerProfileResponse, UserRole, VerificationStatus
from app.services.carbon_service import get_platform_impact


def _append_audit_log(
    db: Session,
    actor: User,
    *,
    action: str,
    entity_type: str,
    entity_id: int | None,
    details: dict,
) -> None:
    db.add(
        AdminAuditLog(
            actor_user_id=actor.id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
        )
    )


def get_admin_dashboard(db: Session) -> dict:
    """Build marketplace totals and impact trends directly from database rows."""
    role_counts = dict(
        db.execute(
            select(User.role, func.count(User.id)).group_by(User.role)
        ).all()
    )
    now = datetime.now(timezone.utc)
    active_listings = db.scalar(
        select(func.count(FoodListing.id)).where(
            FoodListing.status == "active",
            FoodListing.available_quantity > Decimal("0.00"),
            FoodListing.pickup_end > now,
            FoodListing.expiry_datetime > now,
        )
    ) or 0
    completed_reservations = db.scalar(
        select(func.count(Reservation.id)).where(Reservation.reservation_status == "redeemed")
    ) or 0
    total_payments = db.scalar(select(func.count(Payment.id))) or 0
    completed_transactions = db.scalar(
        select(func.count(Payment.id))
        .join(Reservation, Payment.reservation_id == Reservation.id)
        .where(
            Payment.payment_status == "captured",
            Reservation.reservation_status == "redeemed",
        )
    ) or 0
    impact = get_platform_impact(db)

    return {
        "stats": {
            "total_users": sum(role_counts.values()),
            "consumers": role_counts.get("consumer", 0),
            "producers": role_counts.get("producer", 0),
            "admins": role_counts.get("admin", 0),
            "ngo_users": role_counts.get("ngo", 0),
            "active_listings": active_listings,
            "completed_reservations": completed_reservations,
            "total_payments": total_payments,
            "completed_transactions": completed_transactions,
            "total_food_rescued_kg": impact["total_rescued_food_kg"],
            "estimated_co2e_avoided_kg": impact["estimated_co2e_avoided_kg"],
            "pending_verifications": db.scalar(
                select(func.count(ProducerProfile.id)).where(
                    ProducerProfile.verification_status == "pending"
                )
            ) or 0,
        },
        "impact": impact,
    }


def list_admin_users(
    db: Session,
    *,
    query: str | None,
    role: UserRole | None,
    is_active: bool | None,
    offset: int,
    limit: int,
) -> AdminUsersResponse:
    statement = select(User)
    count_statement = select(func.count(User.id))
    filters = []
    if query and query.strip():
        search = f"%{query.strip()}%"
        filters.append(
            or_(
                User.name.ilike(search),
                User.email.ilike(search),
                User.phone.ilike(search),
            )
        )
    if role is not None:
        filters.append(User.role == role)
    if is_active is not None:
        filters.append(User.is_active.is_(is_active))
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)

    total = db.scalar(count_statement) or 0
    users = db.scalars(
        statement.order_by(User.created_at.desc(), User.id.desc()).offset(offset).limit(limit)
    ).all()
    return AdminUsersResponse(
        users=[AdminUserItem.model_validate(user) for user in users],
        total=total,
        offset=offset,
        limit=limit,
    )


def update_user_status(
    db: Session,
    actor: User,
    user_id: int,
    payload: AdminUserStatusRequest,
) -> AdminUserItem:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if target.id == actor.id and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Administrators cannot suspend their own account.",
        )
    if target.role == "admin" and target.is_active and not payload.is_active:
        active_admins = db.scalar(
            select(func.count(User.id)).where(User.role == "admin", User.is_active.is_(True))
        ) or 0
        if active_admins <= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The last active administrator cannot be suspended.",
            )

    previous = target.is_active
    if previous != payload.is_active:
        target.is_active = payload.is_active
        _append_audit_log(
            db,
            actor,
            action="user_reactivated" if payload.is_active else "user_suspended",
            entity_type="user",
            entity_id=target.id,
            details={"email": target.email, "role": target.role, "is_active": payload.is_active},
        )
        db.commit()
        db.refresh(target)
    return AdminUserItem.model_validate(target)


def update_producer_verification(
    db: Session,
    actor: User,
    producer_id: int,
    verification_status: VerificationStatus,
) -> ProducerProfileResponse:
    producer = db.get(ProducerProfile, producer_id)
    if producer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Producer profile not found.")

    previous = producer.verification_status
    if previous != verification_status:
        producer.verification_status = verification_status
        _append_audit_log(
            db,
            actor,
            action="producer_verification_changed",
            entity_type="producer",
            entity_id=producer.id,
            details={"from": previous, "to": verification_status},
        )
        db.commit()
        db.refresh(producer)
    return ProducerProfileResponse.model_validate(producer)


def list_admin_producers(db: Session, *, query: str | None = None) -> list[AdminProducerItem]:
    statement = (
        select(
            ProducerProfile,
            User.name,
            User.email,
            User.phone,
            func.count(FoodListing.id),
        )
        .join(User, ProducerProfile.user_id == User.id)
        .outerjoin(FoodListing, FoodListing.producer_id == ProducerProfile.id)
        .group_by(ProducerProfile.id, User.id)
        .order_by(ProducerProfile.id.desc())
    )
    if query and query.strip():
        search = f"%{query.strip()}%"
        statement = statement.where(
            or_(
                ProducerProfile.business_name.ilike(search),
                User.name.ilike(search),
                User.email.ilike(search),
            )
        )
    return [
        AdminProducerItem(
            id=producer.id,
            user_id=producer.user_id,
            owner_name=owner_name,
            owner_email=owner_email,
            phone=phone,
            business_name=producer.business_name,
            business_type=producer.business_type,
            address=producer.address,
            verification_status=producer.verification_status,
            listings_count=listings_count,
        )
        for producer, owner_name, owner_email, phone, listings_count in db.execute(statement).all()
    ]


def _admin_listings_statement(
    *,
    status_filter: AdminListingStatus,
    query: str | None,
    producer_id: int | None = None,
):
    open_reports = (
        select(ListingReport.listing_id, func.count(ListingReport.id).label("open_reports"))
        .where(ListingReport.status == "open")
        .group_by(ListingReport.listing_id)
        .subquery()
    )
    statement = (
        select(
            FoodListing,
            ProducerProfile.business_name,
            func.coalesce(open_reports.c.open_reports, 0),
        )
        .join(ProducerProfile, FoodListing.producer_id == ProducerProfile.id)
        .outerjoin(open_reports, open_reports.c.listing_id == FoodListing.id)
        .order_by(FoodListing.created_at.desc(), FoodListing.id.desc())
    )
    now = datetime.now(timezone.utc)
    if status_filter == "active":
        statement = statement.where(
            FoodListing.status == "active",
            FoodListing.available_quantity > Decimal("0.00"),
            FoodListing.pickup_end > now,
            FoodListing.expiry_datetime > now,
        )
    elif status_filter == "expired":
        statement = statement.where(
            or_(
                FoodListing.status == "expired",
                and_(
                    FoodListing.status == "active",
                    or_(FoodListing.pickup_end <= now, FoodListing.expiry_datetime <= now),
                ),
            )
        )
    elif status_filter == "reported":
        statement = statement.where(func.coalesce(open_reports.c.open_reports, 0) > 0)
    elif status_filter != "all":
        statement = statement.where(FoodListing.status == status_filter)
    if producer_id is not None:
        statement = statement.where(FoodListing.producer_id == producer_id)
    if query and query.strip():
        search = f"%{query.strip()}%"
        statement = statement.where(
            or_(FoodListing.food_name.ilike(search), ProducerProfile.business_name.ilike(search))
        )
    return statement


def _listing_item(row: tuple[FoodListing, str, int]) -> AdminListingItem:
    listing, business_name, open_report_count = row
    return AdminListingItem(
        id=listing.id,
        producer_id=listing.producer_id,
        business_name=business_name,
        food_name=listing.food_name,
        category=listing.category,
        available_quantity=listing.available_quantity,
        quantity_unit=listing.quantity_unit,
        status=listing.status,
        pickup_end=listing.pickup_end,
        expiry_datetime=listing.expiry_datetime,
        open_report_count=open_report_count,
    )


def list_admin_listings(
    db: Session,
    *,
    status_filter: AdminListingStatus,
    query: str | None = None,
    producer_id: int | None = None,
) -> AdminListingsResponse:
    if producer_id is not None and db.get(ProducerProfile, producer_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producer profile not found.",
        )
    rows = db.execute(
        _admin_listings_statement(
            status_filter=status_filter,
            query=query,
            producer_id=producer_id,
        )
    ).all()
    return AdminListingsResponse(
        listings=[_listing_item(row) for row in rows],
        total=len(rows),
        offset=0,
        limit=len(rows),
    )


def _remove_listing(db: Session, actor: User, listing: FoodListing) -> None:
    if listing.status == "cancelled":
        return
    active_reservations = db.scalar(
        select(func.count(Reservation.id)).where(
            Reservation.listing_id == listing.id,
            Reservation.reservation_status.in_(("pending", "confirmed")),
        )
    ) or 0
    if active_reservations:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Resolve active reservations before removing this listing.",
        )
    previous_status = listing.status
    listing.status = "cancelled"
    _append_audit_log(
        db,
        actor,
        action="listing_removed",
        entity_type="listing",
        entity_id=listing.id,
        details={"from": previous_status, "to": "cancelled", "food_name": listing.food_name},
    )


def remove_admin_listing(db: Session, actor: User, listing_id: int) -> AdminListingItem:
    listing = db.scalar(
        select(FoodListing)
        .options(selectinload(FoodListing.producer))
        .where(FoodListing.id == listing_id)
    )
    if listing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found.")
    _remove_listing(db, actor, listing)
    db.commit()
    db.refresh(listing)
    return AdminListingItem(
        id=listing.id,
        producer_id=listing.producer_id,
        business_name=listing.producer.business_name,
        food_name=listing.food_name,
        category=listing.category,
        available_quantity=listing.available_quantity,
        quantity_unit=listing.quantity_unit,
        status=listing.status,
        pickup_end=listing.pickup_end,
        expiry_datetime=listing.expiry_datetime,
        open_report_count=0,
    )


def list_listing_reports(
    db: Session,
    *,
    status_filter: Literal["open", "reviewed", "dismissed", "removed", "all"] = "open",
) -> AdminReportsResponse:
    statement = (
        select(ListingReport)
        .options(
            selectinload(ListingReport.listing).selectinload(FoodListing.producer),
            selectinload(ListingReport.reporter),
        )
        .order_by(ListingReport.created_at.desc(), ListingReport.id.desc())
    )
    count_statement = select(func.count(ListingReport.id))
    if status_filter != "all":
        statement = statement.where(ListingReport.status == status_filter)
        count_statement = count_statement.where(ListingReport.status == status_filter)
    reports = db.scalars(statement).all()
    return AdminReportsResponse(
        reports=[
            ListingReportResponse(
                id=report.id,
                listing_id=report.listing_id,
                food_name=report.listing.food_name,
                producer_name=report.listing.producer.business_name,
                reporter_name=report.reporter.name,
                reporter_email=report.reporter.email,
                reason=report.reason,
                status=report.status,
                admin_note=report.admin_note,
                created_at=report.created_at,
                resolved_at=report.resolved_at,
            )
            for report in reports
        ],
        total=db.scalar(count_statement) or 0,
        offset=0,
        limit=len(reports),
    )


def moderate_listing_report(
    db: Session,
    actor: User,
    report_id: int,
    payload: ModerateListingReportRequest,
) -> ListingReportResponse:
    report = db.scalar(
        select(ListingReport)
        .options(
            selectinload(ListingReport.listing).selectinload(FoodListing.producer),
            selectinload(ListingReport.reporter),
        )
        .where(ListingReport.id == report_id)
    )
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing report not found.")
    if report.status != "open":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This listing report has already been resolved.",
        )
    if payload.decision == "remove":
        _remove_listing(db, actor, report.listing)

    report.status = {
        "review": "reviewed",
        "dismiss": "dismissed",
        "remove": "removed",
    }[payload.decision]
    report.admin_note = payload.admin_note
    report.resolved_by_user_id = actor.id
    report.resolved_at = datetime.now(timezone.utc)
    report_action = {
        "review": "listing_report_reviewed",
        "dismiss": "listing_report_dismissed",
        "remove": "listing_report_removed",
    }[payload.decision]
    _append_audit_log(
        db,
        actor,
        action=report_action,
        entity_type="listing_report",
        entity_id=report.id,
        details={"listing_id": report.listing_id, "admin_note": report.admin_note},
    )
    db.commit()
    db.refresh(report)
    return ListingReportResponse(
        id=report.id,
        listing_id=report.listing_id,
        food_name=report.listing.food_name,
        producer_name=report.listing.producer.business_name,
        reporter_name=report.reporter.name,
        reporter_email=report.reporter.email,
        reason=report.reason,
        status=report.status,
        admin_note=report.admin_note,
        created_at=report.created_at,
        resolved_at=report.resolved_at,
    )


def list_admin_reservations(
    db: Session,
    *,
    reservation_status: str | None,
    payment_status: str | None,
    offset: int,
    limit: int,
) -> AdminReservationsResponse:
    statement = (
        select(Reservation)
        .options(
            selectinload(Reservation.consumer).selectinload(ConsumerProfile.user),
            selectinload(Reservation.listing)
            .selectinload(FoodListing.producer)
            .selectinload(ProducerProfile.user),
            selectinload(Reservation.payment),
            selectinload(Reservation.pickup_token),
        )
        .order_by(Reservation.created_at.desc(), Reservation.id.desc())
    )
    filters = []
    if reservation_status is not None:
        filters.append(Reservation.reservation_status == reservation_status)
    if payment_status is not None:
        statement = statement.join(Payment, Payment.reservation_id == Reservation.id)
        filters.append(Payment.payment_status == payment_status)
    count_statement = select(func.count(Reservation.id))
    if payment_status is not None:
        count_statement = count_statement.join(Payment, Payment.reservation_id == Reservation.id)
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = db.scalar(count_statement) or 0
    reservations = db.scalars(statement.offset(offset).limit(limit)).all()
    return AdminReservationsResponse(
        reservations=[
            AdminReservationItem(
                id=reservation.id,
                consumer_name=reservation.consumer.user.name,
                consumer_email=reservation.consumer.user.email,
                producer_name=reservation.listing.producer.business_name,
                food_name=reservation.listing.food_name,
                quantity=reservation.quantity,
                quantity_unit=reservation.listing.quantity_unit,
                total_amount=reservation.total_amount,
                reservation_status=reservation.reservation_status,
                payment_status=reservation.payment.payment_status if reservation.payment else None,
                payment_method=reservation.payment.payment_method if reservation.payment else None,
                is_demo_payment=reservation.payment.is_demo if reservation.payment else None,
                transaction_id=reservation.payment.transaction_id if reservation.payment else None,
                pickup_status=reservation.pickup_token.status if reservation.pickup_token else "not_issued",
                picked_up_at=reservation.pickup_token.redeemed_at if reservation.pickup_token else None,
                created_at=reservation.created_at,
            )
            for reservation in reservations
        ],
        total=total,
    )


def list_ngos(db: Session, *, query: str | None = None) -> list[AdminNGOItem]:
    statement = select(NGO).order_by(NGO.id.desc())
    if query and query.strip():
        search = f"%{query.strip()}%"
        statement = statement.where(
            or_(NGO.organization_name.ilike(search), NGO.contact.ilike(search), NGO.address.ilike(search))
        )
    return [AdminNGOItem.model_validate(ngo) for ngo in db.scalars(statement).all()]


def create_ngo(db: Session, actor: User, payload: AdminNGOCreateRequest) -> AdminNGOItem:
    ngo = NGO(
        organization_name=payload.organization_name,
        contact=payload.contact,
        address=payload.address,
        verification_status="pending",
    )
    db.add(ngo)
    try:
        db.flush()
        _append_audit_log(
            db,
            actor,
            action="ngo_created",
            entity_type="ngo",
            entity_id=ngo.id,
            details={"organization_name": ngo.organization_name},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An NGO with this organization name already exists.",
        ) from exc
    db.refresh(ngo)
    return AdminNGOItem.model_validate(ngo)


def update_ngo(
    db: Session,
    actor: User,
    ngo_id: int,
    payload: AdminNGOUpdateRequest,
) -> AdminNGOItem:
    ngo = db.get(NGO, ngo_id)
    if ngo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NGO not found.")
    changed = {}
    for field in ("organization_name", "contact", "address"):
        value = getattr(payload, field)
        if value is not None and value != getattr(ngo, field):
            changed[field] = {"from": getattr(ngo, field), "to": value}
            setattr(ngo, field, value)
    if changed:
        _append_audit_log(
            db,
            actor,
            action="ngo_profile_updated",
            entity_type="ngo",
            entity_id=ngo.id,
            details=changed,
        )
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An NGO with this organization name already exists.",
            ) from exc
        db.refresh(ngo)
    return AdminNGOItem.model_validate(ngo)


def update_ngo_verification(
    db: Session,
    actor: User,
    ngo_id: int,
    payload: AdminNGOVerificationRequest,
) -> AdminNGOItem:
    ngo = db.get(NGO, ngo_id)
    if ngo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NGO not found.")
    previous = ngo.verification_status
    if previous != payload.verification_status:
        ngo.verification_status = payload.verification_status
        _append_audit_log(
            db,
            actor,
            action="ngo_verification_changed",
            entity_type="ngo",
            entity_id=ngo.id,
            details={"from": previous, "to": ngo.verification_status},
        )
        db.commit()
        db.refresh(ngo)
    return AdminNGOItem.model_validate(ngo)


def list_admin_audit_logs(db: Session, *, limit: int) -> AdminAuditLogsResponse:
    rows = db.execute(
        select(AdminAuditLog, User.email)
        .join(User, AdminAuditLog.actor_user_id == User.id)
        .order_by(AdminAuditLog.created_at.desc(), AdminAuditLog.id.desc())
        .limit(limit)
    ).all()
    return AdminAuditLogsResponse(
        logs=[
            AdminAuditLogItem(
                id=log.id,
                actor_user_id=log.actor_user_id,
                actor_email=email,
                action=log.action,
                entity_type=log.entity_type,
                entity_id=log.entity_id,
                details=log.details,
                created_at=log.created_at,
            )
            for log, email in rows
        ]
    )
