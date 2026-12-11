"""Producer portal business logic: listings, AI drafts, reservations, pickup verification, analytics, and notifications."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.models.impact import Notification
from app.models.listing import FoodListing
from app.models.order import PickupToken, Reservation
from app.models.user import ConsumerProfile, ProducerProfile, User
from app.schemas.producer import (
    CATEGORY_LABELS,
    AIDraftListingRequest,
    CategoryBreakdownItem,
    FoodListingCreateRequest,
    FoodListingResponse,
    FoodListingUpdateRequest,
    PickupVerifyRequest,
    PickupVerifyResponse,
    ProducerAnalyticsResponse,
    ProducerListingsResponse,
    ProducerNotificationResponse,
    ProducerOverviewResponse,
    ProducerReservationItem,
)
from app.services.carbon_factors import (
    ESTIMATION_BASIS,
    FACTOR_SOURCE,
    FACTOR_VERSION,
)
from app.services.carbon_service import (
    build_monthly_impact,
    is_audited_impact_record,
    record_completed_pickup_impact,
)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _require_producer_profile(user: User) -> ProducerProfile:
    profile = user.producer_profile
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Producer business profile not found for this account.",
        )
    if profile.verification_status in ("rejected", "suspended"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Your producer account is currently '{profile.verification_status}'. Contact support for assistance.",
        )
    return profile


def _sync_expired_listings(db: Session, producer_id: int) -> None:
    """Transition any past-due active listings to 'expired' in the database."""
    now = datetime.now(timezone.utc)
    active_listings = db.scalars(
        select(FoodListing).where(
            FoodListing.producer_id == producer_id,
            FoodListing.status == "active",
        )
    ).all()

    dirty = False
    for item in active_listings:
        if _ensure_utc(item.expiry_datetime) <= now or _ensure_utc(item.pickup_end) <= now:
            item.status = "expired"
            dirty = True

    if dirty:
        db.commit()


def _serialize_listing(
    listing: FoodListing,
    *,
    active_reservations_count: int = 0,
) -> FoodListingResponse:
    now = datetime.now(timezone.utc)
    exp_utc = _ensure_utc(listing.expiry_datetime)
    end_utc = _ensure_utc(listing.pickup_end)
    is_expired = listing.status == "expired" or exp_utc <= now or end_utc <= now

    discount_pct = 0
    if listing.original_price > Decimal("0.00"):
        discount_pct = int(
            round(
                float(
                    (listing.original_price - listing.discounted_price)
                    / listing.original_price
                    * Decimal("100")
                )
            )
        )

    return FoodListingResponse(
        id=listing.id,
        producer_id=listing.producer_id,
        food_name=listing.food_name,
        category=listing.category,
        category_label=CATEGORY_LABELS.get(listing.category, listing.category.title()),
        description=listing.description,
        image_url=listing.image_url,
        original_price=listing.original_price,
        discounted_price=listing.discounted_price,
        discount_percent=max(0, min(100, discount_pct)),
        available_quantity=listing.available_quantity,
        reserved_quantity=listing.reserved_quantity,
        quantity_unit=listing.quantity_unit,
        unit_weight_kg=listing.unit_weight_kg,
        carbon_factor_key=listing.carbon_factor_key,
        expiry_datetime=exp_utc,
        pickup_start=_ensure_utc(listing.pickup_start),
        pickup_end=end_utc,
        status=listing.status,
        is_expired=is_expired,
        active_reservations_count=active_reservations_count,
        created_at=_ensure_utc(listing.created_at),
    )


def _get_owned_listing(db: Session, producer_id: int, listing_id: int) -> FoodListing:
    listing = db.scalar(
        select(FoodListing).where(
            FoodListing.id == listing_id,
            FoodListing.producer_id == producer_id,
        )
    )
    if listing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food listing not found.",
        )
    return listing


def list_producer_listings(
    db: Session,
    user: User,
    *,
    status_filter: str = "all",
) -> ProducerListingsResponse:
    """Return producer listings filtered by status bucket along with bucket counts."""
    profile = _require_producer_profile(user)
    _sync_expired_listings(db, profile.id)

    all_listings = db.scalars(
        select(FoodListing)
        .where(FoodListing.producer_id == profile.id)
        .order_by(FoodListing.created_at.desc(), FoodListing.id.desc())
    ).all()

    res_counts_rows = db.execute(
        select(Reservation.listing_id, func.count(Reservation.id))
        .join(FoodListing, Reservation.listing_id == FoodListing.id)
        .where(
            FoodListing.producer_id == profile.id,
            Reservation.reservation_status.in_(("pending", "confirmed")),
        )
        .group_by(Reservation.listing_id)
    ).all()
    res_count_map = {listing_id: count for listing_id, count in res_counts_rows}

    counts = {
        "all": len(all_listings),
        "active": 0,
        "reserved": 0,
        "expired": 0,
        "sold_out": 0,
        "draft": 0,
    }

    filtered: list[FoodListingResponse] = []
    for item in all_listings:
        if item.status == "active":
            counts["active"] += 1
        elif item.status == "expired":
            counts["expired"] += 1
        elif item.status == "sold_out":
            counts["sold_out"] += 1
        elif item.status == "draft":
            counts["draft"] += 1

        has_reserved = item.reserved_quantity > Decimal("0.00") or res_count_map.get(item.id, 0) > 0
        if has_reserved:
            counts["reserved"] += 1

        include = (
            status_filter == "all"
            or (status_filter == "reserved" and has_reserved)
            or (status_filter in ("active", "expired", "sold_out", "draft") and item.status == status_filter)
        )
        if include:
            filtered.append(
                _serialize_listing(
                    item,
                    active_reservations_count=res_count_map.get(item.id, 0),
                )
            )

    return ProducerListingsResponse(listings=filtered, counts=counts)


def create_food_listing(
    db: Session,
    user: User,
    payload: FoodListingCreateRequest,
) -> FoodListingResponse:
    """Create a new surplus food listing (active or draft) for the authenticated producer."""
    profile = _require_producer_profile(user)

    listing = FoodListing(
        producer_id=profile.id,
        food_name=payload.food_name,
        category=payload.category,
        description=payload.description,
        image_url=payload.image_url,
        original_price=payload.original_price,
        discounted_price=payload.discounted_price,
        available_quantity=payload.available_quantity,
        reserved_quantity=Decimal("0.00"),
        quantity_unit=payload.quantity_unit,
        unit_weight_kg=payload.unit_weight_kg,
        carbon_factor_key=payload.carbon_factor_key,
        expiry_datetime=payload.expiry_datetime,
        pickup_start=payload.pickup_start,
        pickup_end=payload.pickup_end,
        status=payload.status,
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return _serialize_listing(listing)


def _infer_draft_metadata_from_image(image_url: str) -> tuple[str, str]:
    """Derive a clean initial draft title and category hint from an uploaded image filename."""
    stem = Path(image_url.split("?")[0]).stem.lower()
    keyword_map = [
        (("bread", "croissant", "pastry", "cake", "bakery", "bun", "muffin"), ("bakery", "Artisan Bakery Surplus Box")),
        (("apple", "banana", "mango", "berry", "fruit", "orange"), ("fruits", "Fresh Fruit Rescue Basket")),
        (("veg", "tomato", "salad", "greens", "kale", "carrot"), ("vegetables", "Farm-Fresh Vegetable Crate")),
        (("meal", "curry", "rice", "pasta", "bowl", "bistro", "lunch"), ("cooked_meals", "Chef's Fresh Meal Pack")),
        (("milk", "cheese", "yogurt", "paneer", "butter", "dairy"), ("dairy", "Fresh Dairy Surplus Bundle")),
        (("grocery", "pantry", "grain", "beans", "snack"), ("grocery", "Pantry & Grocery Rescue Pack")),
    ]
    for keywords, result in keyword_map:
        if any(word in stem for word in keywords):
            return result
    return ("other", "Surplus Food Draft (Review Required)")


def create_ai_draft_listing(
    db: Session,
    user: User,
    payload: AIDraftListingRequest,
) -> FoodListingResponse:
    """Create a 'draft' food listing from an uploaded image for mandatory producer approval."""
    profile = _require_producer_profile(user)
    inferred_cat, inferred_name = _infer_draft_metadata_from_image(payload.image_url)

    now = datetime.now(timezone.utc)
    pickup_start = payload.pickup_start or (now + timedelta(hours=1))
    pickup_end = payload.pickup_end or (pickup_start + timedelta(hours=2))
    expiry_dt = payload.expiry_datetime or (pickup_end + timedelta(hours=2))

    if pickup_end <= pickup_start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Pickup end time must be after pickup start time.",
        )
    if pickup_end > expiry_dt:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Pickup window cannot end after the food expiry date and time.",
        )

    listing = FoodListing(
        producer_id=profile.id,
        food_name=(payload.food_name or inferred_name).strip(),
        category=payload.category or inferred_cat,
        description=(
            payload.description.strip()
            if payload.description
            else "AI-assisted draft created from uploaded photo. Please verify ingredients, food safety, and pickup window before publishing."
        ),
        image_url=payload.image_url,
        original_price=payload.original_price,
        discounted_price=payload.discounted_price,
        available_quantity=payload.available_quantity,
        reserved_quantity=Decimal("0.00"),
        quantity_unit=payload.quantity_unit,
        unit_weight_kg=payload.unit_weight_kg,
        carbon_factor_key=payload.carbon_factor_key,
        expiry_datetime=expiry_dt,
        pickup_start=pickup_start,
        pickup_end=pickup_end,
        status="draft",
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return _serialize_listing(listing)


def update_food_listing(
    db: Session,
    user: User,
    listing_id: int,
    payload: FoodListingUpdateRequest,
) -> FoodListingResponse:
    """Edit listing attributes and inventory while enforcing pricing, quantity, and expiry rules."""
    profile = _require_producer_profile(user)
    listing = _get_owned_listing(db, profile.id, listing_id)

    new_original = payload.original_price if payload.original_price is not None else listing.original_price
    new_discounted = payload.discounted_price if payload.discounted_price is not None else listing.discounted_price
    new_qty = payload.available_quantity if payload.available_quantity is not None else listing.available_quantity
    new_expiry = payload.expiry_datetime if payload.expiry_datetime is not None else _ensure_utc(listing.expiry_datetime)
    new_start = payload.pickup_start if payload.pickup_start is not None else _ensure_utc(listing.pickup_start)
    new_end = payload.pickup_end if payload.pickup_end is not None else _ensure_utc(listing.pickup_end)
    target_status = payload.status if payload.status is not None else listing.status

    if new_discounted > new_original:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Discounted price cannot exceed the original price.",
        )
    if new_end <= new_start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Pickup end time must be after pickup start time.",
        )
    if new_end > new_expiry:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Pickup window cannot end after the expiry date and time.",
        )

    now = datetime.now(timezone.utc)
    if target_status == "active":
        if new_expiry <= now or new_end <= now:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Cannot publish an expired listing. Update expiry and pickup times to the future.",
            )
        if new_qty == Decimal("0.00"):
            if payload.status == "active" and listing.status == "draft":
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Available quantity must be greater than zero to publish.",
                )
            target_status = "sold_out"
    elif target_status == "sold_out" and new_qty > Decimal("0.00") and new_expiry > now and new_end > now:
        target_status = "active"

    if payload.food_name is not None:
        listing.food_name = payload.food_name
    if payload.category is not None:
        listing.category = payload.category
    if payload.description is not None:
        listing.description = payload.description.strip() or None
    if payload.image_url is not None:
        listing.image_url = payload.image_url

    listing.original_price = new_original
    listing.discounted_price = new_discounted
    listing.available_quantity = new_qty
    if payload.quantity_unit is not None:
        listing.quantity_unit = payload.quantity_unit
    if "unit_weight_kg" in payload.model_fields_set:
        listing.unit_weight_kg = payload.unit_weight_kg
    if "carbon_factor_key" in payload.model_fields_set:
        listing.carbon_factor_key = payload.carbon_factor_key
    listing.expiry_datetime = new_expiry
    listing.pickup_start = new_start
    listing.pickup_end = new_end
    listing.status = target_status

    db.commit()
    db.refresh(listing)
    return _serialize_listing(listing)


def approve_draft_listing(
    db: Session,
    user: User,
    listing_id: int,
) -> FoodListingResponse:
    """Approve an AI-generated or saved draft listing and publish it as active."""
    profile = _require_producer_profile(user)
    listing = _get_owned_listing(db, profile.id, listing_id)

    if listing.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only draft listings can be approved (current status: '{listing.status}').",
        )

    now = datetime.now(timezone.utc)
    if _ensure_utc(listing.expiry_datetime) <= now or _ensure_utc(listing.pickup_end) <= now:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Cannot publish an expired draft. Update expiry and pickup times before approving.",
        )

    if listing.available_quantity <= Decimal("0.00"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Available quantity must be greater than zero before publishing.",
        )

    listing.status = "active"
    db.commit()
    db.refresh(listing)
    return _serialize_listing(listing)


def delete_food_listing(db: Session, user: User, listing_id: int) -> None:
    """Delete a producer's listing if it has no linked reservations."""
    profile = _require_producer_profile(user)
    listing = _get_owned_listing(db, profile.id, listing_id)

    res_count = db.scalar(
        select(func.count(Reservation.id)).where(Reservation.listing_id == listing.id)
    ) or 0
    if res_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a listing that has existing reservations. Mark it cancelled instead.",
        )

    db.delete(listing)
    db.commit()


def list_producer_reservations(
    db: Session,
    user: User,
    *,
    status_filter: str = "all",
) -> list[ProducerReservationItem]:
    """List reservations made against this producer's food listings."""
    profile = _require_producer_profile(user)

    stmt = (
        select(Reservation)
        .join(FoodListing, Reservation.listing_id == FoodListing.id)
        .options(
            selectinload(Reservation.listing),
            selectinload(Reservation.consumer).selectinload(ConsumerProfile.user),
            selectinload(Reservation.payment),
            selectinload(Reservation.pickup_token),
        )
        .where(FoodListing.producer_id == profile.id)
        .order_by(Reservation.created_at.desc(), Reservation.id.desc())
    )
    if status_filter != "all":
        stmt = stmt.where(Reservation.reservation_status == status_filter)

    rows = db.scalars(stmt).all()
    items: list[ProducerReservationItem] = []
    for res in rows:
        consumer_user = res.consumer.user
        items.append(
            ProducerReservationItem(
                id=res.id,
                listing_id=res.listing_id,
                food_name=res.listing.food_name,
                category=res.listing.category,
                consumer_name=consumer_user.name,
                consumer_email=consumer_user.email,
                consumer_phone=consumer_user.phone,
                quantity=res.quantity,
                quantity_unit=res.listing.quantity_unit,
                total_amount=res.total_amount,
                reservation_status=res.reservation_status,
                payment_status=res.payment.payment_status if res.payment else None,
                pickup_token_status=res.pickup_token.status if res.pickup_token else None,
                pickup_start=_ensure_utc(res.listing.pickup_start),
                pickup_end=_ensure_utc(res.listing.pickup_end),
                created_at=_ensure_utc(res.created_at),
            )
        )
    return items


def verify_producer_pickup(
    db: Session,
    user: User,
    payload: PickupVerifyRequest,
) -> PickupVerifyResponse:
    """Atomically verify a paid pickup token and mark its reservation redeemed."""
    profile = _require_producer_profile(user)
    now = datetime.now(timezone.utc)
    token_hash = hashlib.sha256(payload.pickup_code.strip().encode("utf-8")).hexdigest()
    pickup_token = db.scalar(
        select(PickupToken)
        .join(Reservation, PickupToken.reservation_id == Reservation.id)
        .join(FoodListing, Reservation.listing_id == FoodListing.id)
        .where(
            PickupToken.token_hash == token_hash,
            FoodListing.producer_id == profile.id,
        )
        .with_for_update(of=PickupToken)
    )
    if pickup_token is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No matching pickup reservation found for your store.",
        )

    reservation = db.scalar(
        select(Reservation)
        .options(
            selectinload(Reservation.listing),
            selectinload(Reservation.consumer).selectinload(ConsumerProfile.user),
            selectinload(Reservation.pickup_token),
            selectinload(Reservation.payment),
            selectinload(Reservation.carbon_impact_record),
        )
        .where(Reservation.id == pickup_token.reservation_id)
        .with_for_update(of=Reservation)
    )
    if reservation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No matching pickup reservation found for your store.",
        )

    if reservation.reservation_status == "redeemed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This pickup has already been verified and redeemed.",
        )
    if reservation.reservation_status in ("cancelled", "expired"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot verify pickup for a '{reservation.reservation_status}' reservation.",
        )
    if reservation.reservation_status != "confirmed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only confirmed reservations can be picked up.",
        )
    if reservation.payment is None or reservation.payment.payment_status != "captured":
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="A successful payment is required before pickup.",
        )
    if pickup_token.status != "active":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Pickup token is '{pickup_token.status}' and cannot be redeemed.",
        )

    pickup_start = _ensure_utc(reservation.listing.pickup_start)
    pickup_end = _ensure_utc(reservation.listing.pickup_end)
    expiry = min(_ensure_utc(pickup_token.expires_at), _ensure_utc(reservation.listing.expiry_datetime))
    if now < pickup_start:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The pickup window has not started yet.",
        )
    if now >= pickup_end or now >= expiry:
        pickup_token.status = "expired"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pickup token has expired or the pickup window has ended.",
        )

    inventory_result = db.execute(
        update(FoodListing)
        .where(
            FoodListing.id == reservation.listing_id,
            FoodListing.reserved_quantity >= reservation.quantity,
        )
        .values(reserved_quantity=FoodListing.reserved_quantity - reservation.quantity)
    )
    if inventory_result.rowcount != 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Reserved inventory could not be reconciled for pickup.",
        )

    pickup_token.status = "redeemed"
    pickup_token.redeemed_at = now
    reservation.reservation_status = "redeemed"

    impact_record = record_completed_pickup_impact(db, reservation, now)
    estimated_co2e = impact_record.estimated_co2e if impact_record is not None else None

    db.add(
        Notification(
            user_id=user.id,
            message=f"Pickup verified for Reservation #{reservation.id}: {reservation.quantity} {reservation.listing.quantity_unit} of {reservation.listing.food_name}.",
        )
    )
    db.commit()

    return PickupVerifyResponse(
        reservation_id=reservation.id,
        food_name=reservation.listing.food_name,
        consumer_name=reservation.consumer.user.name,
        quantity=reservation.quantity,
        quantity_unit=reservation.listing.quantity_unit,
        total_amount=reservation.total_amount,
        estimated_co2e_kg=estimated_co2e,
        impact_estimate_status="estimated" if impact_record is not None else "unavailable",
        redeemed_at=now,
        reservation_status=reservation.reservation_status,
        message="Pickup verified and marked as redeemed.",
    )


def get_producer_analytics(db: Session, user: User) -> ProducerAnalyticsResponse:
    """Compute sales analytics and CO2e environmental impact from database records."""
    profile = _require_producer_profile(user)
    _sync_expired_listings(db, profile.id)

    listings = db.scalars(
        select(FoodListing).where(FoodListing.producer_id == profile.id)
    ).all()
    reservations = db.scalars(
        select(Reservation)
        .join(FoodListing, Reservation.listing_id == FoodListing.id)
        .options(
            selectinload(Reservation.listing),
            selectinload(Reservation.carbon_impact_record),
            selectinload(Reservation.pickup_token),
        )
        .where(FoodListing.producer_id == profile.id)
    ).all()

    total_revenue = Decimal("0.00")
    redeemed_revenue = Decimal("0.00")
    pending_revenue = Decimal("0.00")
    confirmed_orders = 0
    redeemed_orders = 0
    cancelled_orders = 0
    total_units_rescued = Decimal("0.00")
    total_kg = Decimal("0.000")
    total_co2e = Decimal("0.0000")

    category_stats: dict[str, dict] = {}
    for item in listings:
        bucket = category_stats.setdefault(
            item.category,
            {
                "listings_count": 0,
                "units_rescued": Decimal("0.00"),
                "revenue": Decimal("0.00"),
                "estimated_co2e_kg": Decimal("0.0000"),
            },
        )
        bucket["listings_count"] += 1

    for res in reservations:
        cat = res.listing.category
        bucket = category_stats.setdefault(
            cat,
            {
                "listings_count": 0,
                "units_rescued": Decimal("0.00"),
                "revenue": Decimal("0.00"),
                "estimated_co2e_kg": Decimal("0.0000"),
            },
        )

        if res.reservation_status == "redeemed":
            redeemed_orders += 1
            redeemed_revenue += res.total_amount
            total_revenue += res.total_amount
        elif res.reservation_status == "confirmed":
            confirmed_orders += 1
            pending_revenue += res.total_amount
            total_revenue += res.total_amount
        elif res.reservation_status == "pending":
            pending_revenue += res.total_amount
        elif res.reservation_status == "cancelled":
            cancelled_orders += 1

        if res.reservation_status in ("confirmed", "redeemed"):
            bucket["revenue"] += res.total_amount
        if res.reservation_status == "redeemed":
            total_units_rescued += res.quantity
            bucket["units_rescued"] += res.quantity
            if is_audited_impact_record(res.carbon_impact_record):
                record = res.carbon_impact_record
                total_kg += record.rescued_quantity
                total_co2e += record.estimated_co2e
                bucket["estimated_co2e_kg"] += record.estimated_co2e

    discount_values = [
        float((item.original_price - item.discounted_price) / item.original_price * Decimal("100"))
        for item in listings
        if item.original_price > Decimal("0.00")
    ]
    avg_discount = round(sum(discount_values) / len(discount_values), 1) if discount_values else 0.0

    categories = [
        CategoryBreakdownItem(
            category=cat,
            category_label=CATEGORY_LABELS.get(cat, cat.title()),
            listings_count=data["listings_count"],
            units_rescued=data["units_rescued"],
            revenue=data["revenue"],
            estimated_co2e_kg=data["estimated_co2e_kg"],
        )
        for cat, data in sorted(category_stats.items())
    ]

    return ProducerAnalyticsResponse(
        total_revenue=total_revenue,
        redeemed_revenue=redeemed_revenue,
        pending_revenue=pending_revenue,
        total_orders=len(reservations),
        confirmed_orders=confirmed_orders,
        redeemed_orders=redeemed_orders,
        cancelled_orders=cancelled_orders,
        average_discount_percent=avg_discount,
        total_units_rescued=total_units_rescued,
        estimated_food_weight_kg=total_kg,
        emission_factor_kg_co2e_per_kg=None,
        emission_factor_source=FACTOR_SOURCE,
        emission_factor_version=FACTOR_VERSION,
        estimation_basis=ESTIMATION_BASIS,
        data_mode=(
            "DEVELOPMENT / SAMPLE DATA"
            if settings.APP_ENV.casefold() in {"development", "dev", "test"}
            else "LIVE DATA"
        ),
        impact_estimate_count=sum(
            1 for res in reservations
            if res.reservation_status == "redeemed"
            and is_audited_impact_record(res.carbon_impact_record)
        ),
        impact_unavailable_count=sum(
            1 for res in reservations
            if res.reservation_status == "redeemed"
            and not is_audited_impact_record(res.carbon_impact_record)
        ),
        total_co2e_avoided_kg=total_co2e,
        categories=categories,
        monthly_impact=build_monthly_impact(
            [res for res in reservations if res.reservation_status == "redeemed"]
        ),
    )


def get_producer_overview(db: Session, user: User) -> ProducerOverviewResponse:
    """Return high-level metrics for the Producer dashboard Overview section."""
    profile = _require_producer_profile(user)
    listings_data = list_producer_listings(db, user, status_filter="all")
    analytics = get_producer_analytics(db, user)

    unread_notifications = (
        db.scalar(
            select(func.count(Notification.id)).where(
                Notification.user_id == user.id,
                Notification.read_status.is_(False),
            )
        )
        or 0
    )

    counts = listings_data.counts
    return ProducerOverviewResponse(
        verification_status=profile.verification_status,
        business_name=profile.business_name,
        business_type=profile.business_type,
        address=profile.address,
        active_listings=counts["active"],
        draft_listings=counts["draft"],
        reserved_listings=counts["reserved"],
        sold_out_listings=counts["sold_out"],
        expired_listings=counts["expired"],
        total_reservations=analytics.total_orders,
        pending_pickups=analytics.confirmed_orders,
        redeemed_pickups=analytics.redeemed_orders,
        recovered_revenue=analytics.total_revenue,
        estimated_co2e_kg=analytics.total_co2e_avoided_kg,
        unread_notifications=unread_notifications,
    )


def list_producer_notifications(
    db: Session,
    user: User,
) -> list[ProducerNotificationResponse]:
    """Fetch all notifications for the producer account, newest first."""
    _require_producer_profile(user)
    rows = db.scalars(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
    ).all()
    return [ProducerNotificationResponse.model_validate(item) for item in rows]


def mark_notification_read(
    db: Session,
    user: User,
    notification_id: int,
) -> ProducerNotificationResponse:
    """Mark a single producer notification as read."""
    _require_producer_profile(user)
    notif = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user.id,
        )
    )
    if notif is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )
    notif.read_status = True
    db.commit()
    db.refresh(notif)
    return ProducerNotificationResponse.model_validate(notif)


def mark_all_notifications_read(db: Session, user: User) -> int:
    """Mark all unread notifications for the producer account as read."""
    _require_producer_profile(user)
    unread = db.scalars(
        select(Notification).where(
            Notification.user_id == user.id,
            Notification.read_status.is_(False),
        )
    ).all()
    for notif in unread:
        notif.read_status = True
    db.commit()
    return len(unread)
