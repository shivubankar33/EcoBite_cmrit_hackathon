"""Consumer Marketplace business logic: discovery, filters, atomic reservations, QR tickets, favourites, and carbon savings."""

from __future__ import annotations

import hashlib
import math
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.models.admin import ListingReport
from app.models.impact import Favourite, Notification
from app.models.listing import FoodListing
from app.models.order import Payment, PickupToken, Reservation
from app.models.user import ConsumerProfile, ProducerProfile, User
from app.schemas.consumer import (
    ConsumerCarbonCategoryItem,
    ConsumerCarbonSavingsResponse,
    ConsumerCategorySummary,
    ConsumerFavouriteProducerItem,
    ConsumerFavouriteToggleResponse,
    ConsumerHomeResponse,
    ConsumerListingItem,
    ConsumerListingsResponse,
    ConsumerOrderItem,
    ConsumerPickupTicketResponse,
    ConsumerProducerSummary,
    ConsumerReservationCreateRequest,
)
from app.schemas.admin import CreateListingReportRequest, CreateListingReportResponse
from app.schemas.producer import CATEGORY_LABELS
from app.services.carbon_factors import (
    ESTIMATION_BASIS,
    FACTOR_SOURCE,
    FACTOR_VERSION,
)
from app.services.carbon_service import (
    build_consumer_carbon_history,
    build_monthly_impact,
    estimate_listing_unit_co2e,
    is_audited_impact_record,
)
from app.services.reservation_service import (
    InsufficientInventoryError,
    InvalidQuantityError,
    InvalidReservationStateError,
    ListingNotFoundError,
    ListingUnavailableError,
    ReservationError,
    cancel_reservation_atomic,
    create_reservation_atomic,
)

def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _require_consumer_profile(user: User) -> ConsumerProfile:
    profile = user.consumer_profile
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Consumer profile not found for this account.",
        )
    return profile


def report_consumer_listing(
    db: Session,
    user: User,
    listing_id: int,
    payload: CreateListingReportRequest,
) -> CreateListingReportResponse:
    """Create one open report per consumer/listing pair."""
    listing = db.get(FoodListing, listing_id)
    if listing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found.")
    existing = db.scalar(
        select(ListingReport.id).where(
            ListingReport.listing_id == listing_id,
            ListingReport.reporter_user_id == user.id,
            ListingReport.status == "open",
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have an open report for this listing.",
        )
    report = ListingReport(
        listing_id=listing_id,
        reporter_user_id=user.id,
        reason=payload.reason,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return CreateListingReportResponse(
        id=report.id,
        listing_id=report.listing_id,
        status="open",
        created_at=report.created_at,
    )


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    return round(2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 2)


def _resolve_reference_location(
    profile: ConsumerProfile,
    lat: float | None,
    lng: float | None,
) -> dict | None:
    if lat is not None and lng is not None:
        return {"label": "Current location", "latitude": lat, "longitude": lng}
    for loc in profile.saved_locations or []:
        if loc.get("latitude") is not None and loc.get("longitude") is not None:
            return {
                "label": loc.get("label", "Saved location"),
                "latitude": float(loc["latitude"]),
                "longitude": float(loc["longitude"]),
            }
    return None


def _demo_payment_succeeds() -> bool:
    """Simulate a payment outcome without contacting or collecting from a payment provider."""
    return secrets.randbelow(100) < 90


def _sync_expired_marketplace_listings(db: Session) -> None:
    """Mark any past-due active listings as expired so consumers never see stale offers."""
    now = datetime.now(timezone.utc)
    active_rows = db.scalars(
        select(FoodListing).where(FoodListing.status == "active")
    ).all()
    dirty = False
    for item in active_rows:
        if _ensure_utc(item.expiry_datetime) <= now or _ensure_utc(item.pickup_end) <= now:
            item.status = "expired"
            dirty = True
    if dirty:
        db.commit()


def _serialize_consumer_listing(
    listing: FoodListing,
    *,
    favourite_producer_ids: set[int],
    active_reservation_by_listing: dict[int, int],
    ref_location: dict | None,
    now: datetime,
) -> ConsumerListingItem:
    exp_utc = _ensure_utc(listing.expiry_datetime)
    start_utc = _ensure_utc(listing.pickup_start)
    end_utc = _ensure_utc(listing.pickup_end)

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
        discount_pct = max(0, min(100, discount_pct))

    producer = listing.producer
    p_lat = float(producer.latitude)
    p_lng = float(producer.longitude)
    distance_km: float | None = None
    if ref_location is not None and not (p_lat == 0.0 and p_lng == 0.0):
        distance_km = _haversine_km(
            ref_location["latitude"],
            ref_location["longitude"],
            p_lat,
            p_lng,
        )

    listing_impact = estimate_listing_unit_co2e(
        listing.carbon_factor_key,
        listing.quantity_unit,
        listing.unit_weight_kg,
    )
    co2e_per_unit = listing_impact[0] if listing_impact is not None else None

    is_available = (
        listing.status == "active"
        and listing.available_quantity > Decimal("0.00")
        and exp_utc > now
        and end_utc > now
        and producer.verification_status not in ("rejected", "suspended")
    )

    return ConsumerListingItem(
        id=listing.id,
        food_name=listing.food_name,
        category=listing.category,
        category_label=CATEGORY_LABELS.get(listing.category, listing.category.title()),
        description=listing.description,
        image_url=listing.image_url,
        original_price=listing.original_price,
        discounted_price=listing.discounted_price,
        discount_percent=discount_pct,
        available_quantity=listing.available_quantity,
        reserved_quantity=listing.reserved_quantity,
        quantity_unit=listing.quantity_unit,
        expiry_datetime=exp_utc,
        pickup_start=start_utc,
        pickup_end=end_utc,
        pickup_available_now=(start_utc <= now <= end_utc),
        status=listing.status,
        is_available=is_available,
        distance_km=distance_km,
        estimated_co2e_per_unit_kg=co2e_per_unit,
        carbon_factor_label=listing_impact[1].label if listing_impact is not None else None,
        estimation_basis=ESTIMATION_BASIS if listing_impact is not None else None,
        existing_active_reservation_id=active_reservation_by_listing.get(listing.id),
        created_at=_ensure_utc(listing.created_at),
        producer=ConsumerProducerSummary(
            id=producer.id,
            business_name=producer.business_name,
            business_type=producer.business_type,
            address=producer.address,
            latitude=producer.latitude,
            longitude=producer.longitude,
            verification_status=producer.verification_status,
            is_favourited=(producer.id in favourite_producer_ids),
        ),
    )


def _fetch_valid_listings(
    db: Session,
    profile: ConsumerProfile,
    *,
    lat: float | None = None,
    lng: float | None = None,
) -> tuple[list[ConsumerListingItem], dict | None]:
    _sync_expired_marketplace_listings(db)
    now = datetime.now(timezone.utc)
    ref_location = _resolve_reference_location(profile, lat, lng)

    fav_ids = set(
        db.scalars(
            select(Favourite.producer_id).where(Favourite.consumer_id == profile.id)
        ).all()
    )
    active_res_rows = db.execute(
        select(Reservation.listing_id, Reservation.id).where(
            Reservation.consumer_id == profile.id,
            Reservation.reservation_status.in_(("pending", "confirmed")),
        )
    ).all()
    active_res_map = {listing_id: res_id for listing_id, res_id in active_res_rows}

    rows = db.scalars(
        select(FoodListing)
        .join(ProducerProfile, FoodListing.producer_id == ProducerProfile.id)
        .join(User, ProducerProfile.user_id == User.id)
        .options(selectinload(FoodListing.producer))
        .where(
            FoodListing.status == "active",
            FoodListing.available_quantity > Decimal("0.00"),
            User.is_active.is_(True),
            ProducerProfile.verification_status.notin_(("rejected", "suspended")),
        )
        .order_by(FoodListing.created_at.desc(), FoodListing.id.desc())
    ).all()

    items: list[ConsumerListingItem] = []
    for row in rows:
        serialized = _serialize_consumer_listing(
            row,
            favourite_producer_ids=fav_ids,
            active_reservation_by_listing=active_res_map,
            ref_location=ref_location,
            now=now,
        )
        if serialized.is_available:
            items.append(serialized)
    return items, ref_location


def _build_category_summaries(items: list[ConsumerListingItem]) -> list[ConsumerCategorySummary]:
    buckets: dict[str, dict] = {
        key: {
            "category": key,
            "label": label,
            "count": 0,
            "max_discount": 0,
            "min_price": None,
        }
        for key, label in CATEGORY_LABELS.items()
    }
    for item in items:
        b = buckets.get(item.category)
        if b is None:
            continue
        b["count"] += 1
        if item.discount_percent > b["max_discount"]:
            b["max_discount"] = item.discount_percent
        if b["min_price"] is None or item.discounted_price < b["min_price"]:
            b["min_price"] = item.discounted_price

    return [
        ConsumerCategorySummary(
            category=b["category"],
            label=b["label"],
            active_listings_count=b["count"],
            max_discount_percent=b["max_discount"],
            min_discounted_price=b["min_price"],
        )
        for b in buckets.values()
    ]


def list_consumer_marketplace_listings(
    db: Session,
    user: User,
    *,
    q: str = "",
    category: str = "all",
    max_price: Decimal | None = None,
    min_discount: int | None = None,
    max_distance_km: float | None = None,
    pickup_availability: str = "all",
    sort: str = "latest",
    lat: float | None = None,
    lng: float | None = None,
) -> ConsumerListingsResponse:
    """Query, filter, and sort valid available food listings for consumers."""
    profile = _require_consumer_profile(user)
    valid_items, ref_location = _fetch_valid_listings(db, profile, lat=lat, lng=lng)
    categories = _build_category_summaries(valid_items)

    now = datetime.now(timezone.utc)
    end_of_24h = now + timedelta(hours=24)
    query_lower = q.strip().lower()

    filtered: list[ConsumerListingItem] = []
    for item in valid_items:
        if query_lower:
            haystack = f"{item.food_name} {item.description or ''} {item.producer.business_name}".lower()
            if query_lower not in haystack:
                continue
        if category != "all" and item.category != category:
            continue
        if max_price is not None and item.discounted_price > max_price:
            continue
        if min_discount is not None and item.discount_percent < min_discount:
            continue
        if max_distance_km is not None:
            if item.distance_km is None or item.distance_km > max_distance_km:
                continue

        if pickup_availability == "now" and not item.pickup_available_now:
            continue
        if pickup_availability == "today" and item.pickup_start > end_of_24h:
            continue
        if pickup_availability == "upcoming" and item.pickup_start <= now:
            continue

        filtered.append(item)

    if sort == "discount":
        filtered.sort(key=lambda x: (-x.discount_percent, -x.created_at.timestamp()))
    elif sort == "price_asc":
        filtered.sort(key=lambda x: (x.discounted_price, -x.discount_percent))
    elif sort == "distance":
        filtered.sort(
            key=lambda x: (
                x.distance_km if x.distance_km is not None else float("inf"),
                -x.created_at.timestamp(),
            )
        )
    else:
        filtered.sort(key=lambda x: x.created_at, reverse=True)

    return ConsumerListingsResponse(
        listings=filtered,
        total=len(filtered),
        categories=categories,
        reference_location=ref_location,
    )


def get_consumer_home(
    db: Session,
    user: User,
    *,
    lat: float | None = None,
    lng: float | None = None,
) -> ConsumerHomeResponse:
    """Build Consumer Home overview from real listings, reservations, and carbon records."""
    profile = _require_consumer_profile(user)
    valid_items, _ = _fetch_valid_listings(db, profile, lat=lat, lng=lng)
    categories = _build_category_summaries(valid_items)

    nearby = sorted(
        valid_items,
        key=lambda x: (
            x.distance_km if x.distance_km is not None else float("inf"),
            -x.discount_percent,
        ),
    )[:6]
    latest = valid_items[:6]
    top_discounts = sorted(valid_items, key=lambda x: -x.discount_percent)[:6]

    active_reservations_count = (
        db.scalar(
            select(func.count(Reservation.id)).where(
                Reservation.consumer_id == profile.id,
                Reservation.reservation_status.in_(("pending", "confirmed")),
            )
        )
        or 0
    )

    carbon = get_consumer_carbon_savings(db, user)

    return ConsumerHomeResponse(
        nearby_listings=nearby,
        latest_listings=latest,
        top_discount_listings=top_discounts,
        categories=categories,
        saved_locations=profile.saved_locations or [],
        active_reservations_count=active_reservations_count,
        total_co2e_saved_kg=carbon.total_co2e_saved_kg,
        total_meals_rescued=carbon.total_orders,
    )


def get_consumer_categories(db: Session, user: User) -> list[ConsumerCategorySummary]:
    """Return all 7 food categories with live available listing counts."""
    profile = _require_consumer_profile(user)
    valid_items, _ = _fetch_valid_listings(db, profile)
    return _build_category_summaries(valid_items)


def get_consumer_listing_detail(
    db: Session,
    user: User,
    listing_id: int,
    *,
    lat: float | None = None,
    lng: float | None = None,
) -> ConsumerListingItem:
    """Return detailed food listing info for consumers."""
    profile = _require_consumer_profile(user)
    _sync_expired_marketplace_listings(db)
    now = datetime.now(timezone.utc)
    ref_location = _resolve_reference_location(profile, lat, lng)

    listing = db.scalar(
        select(FoodListing)
        .options(selectinload(FoodListing.producer))
        .where(FoodListing.id == listing_id)
    )
    if (
        listing is None
        or listing.status in ("draft", "cancelled")
        or not listing.producer.user.is_active
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food listing not found.",
        )

    fav_ids = set(
        db.scalars(
            select(Favourite.producer_id).where(Favourite.consumer_id == profile.id)
        ).all()
    )
    active_res_id = db.scalar(
        select(Reservation.id).where(
            Reservation.consumer_id == profile.id,
            Reservation.listing_id == listing.id,
            Reservation.reservation_status.in_(("pending", "confirmed")),
        )
    )
    active_map = {listing.id: active_res_id} if active_res_id is not None else {}

    return _serialize_consumer_listing(
        listing,
        favourite_producer_ids=fav_ids,
        active_reservation_by_listing=active_map,
        ref_location=ref_location,
        now=now,
    )


def create_consumer_reservation(
    db: Session,
    user: User,
    payload: ConsumerReservationCreateRequest,
) -> ConsumerOrderItem:
    """Reserve inventory and record a demo payment before confirming and issuing a QR ticket."""
    profile = _require_consumer_profile(user)
    _sync_expired_marketplace_listings(db)
    now = datetime.now(timezone.utc)

    # Prevent duplicate active reservation for the same listing by the same consumer
    existing_active = db.scalar(
        select(Reservation.id).where(
            Reservation.consumer_id == profile.id,
            Reservation.listing_id == payload.listing_id,
            Reservation.reservation_status.in_(("pending", "confirmed")),
        )
    )
    if existing_active is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have an active reservation for this listing. View it in My Orders or cancel it first.",
        )

    listing_check = db.scalar(
        select(FoodListing)
        .options(selectinload(FoodListing.producer))
        .where(FoodListing.id == payload.listing_id)
    )
    if listing_check is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food listing not found.",
        )
    if (
        not listing_check.producer.user.is_active
        or listing_check.producer.verification_status in ("rejected", "suspended")
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This producer is not currently accepting reservations.",
        )
    if _ensure_utc(listing_check.expiry_datetime) <= now or _ensure_utc(listing_check.pickup_end) <= now:
        if listing_check.status == "active":
            listing_check.status = "expired"
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This food listing has expired and can no longer be reserved.",
        )

    try:
        reservation = create_reservation_atomic(
            db,
            consumer_id=profile.id,
            listing_id=payload.listing_id,
            quantity=payload.quantity,
            notify_producer=False,
        )
    except ListingNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidQuantityError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    except (ListingUnavailableError, InsufficientInventoryError) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    payment_succeeded = _demo_payment_succeeds()
    db.add(
        Payment(
            reservation_id=reservation.id,
            transaction_id=f"ECO-DEMO-{uuid4().hex.upper()}",
            payment_method=payload.payment_method,
            is_demo=True,
            amount=reservation.total_amount,
            payment_status="captured" if payment_succeeded else "failed",
        )
    )

    pickup_code: str | None = None
    if payment_succeeded:
        reservation.reservation_status = "confirmed"
        pickup_code = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(pickup_code.encode("utf-8")).hexdigest()
        db.add(
            PickupToken(
                reservation_id=reservation.id,
                token_hash=token_hash,
                expires_at=_ensure_utc(listing_check.pickup_end),
                status="active",
            )
        )
        db.add(
            Notification(
                user_id=user.id,
                message=(
                    f"Reservation #{reservation.id} confirmed for {reservation.quantity} "
                    f"{listing_check.quantity_unit} of {listing_check.food_name}."
                ),
            )
        )
        db.add(
            Notification(
                user_id=listing_check.producer.user_id,
                message=(
                    f"Paid reservation #{reservation.id} for {reservation.quantity} "
                    f"{listing_check.quantity_unit} of {listing_check.food_name}."
                ),
            )
        )
    else:
        try:
            cancel_reservation_atomic(db, reservation_id=reservation.id)
        except ReservationError as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to release inventory after simulated payment failure.",
            ) from exc

    db.commit()

    loaded = db.scalar(
        select(Reservation)
        .options(
            selectinload(Reservation.listing).selectinload(FoodListing.producer),
            selectinload(Reservation.pickup_token),
            selectinload(Reservation.carbon_impact_record),
            selectinload(Reservation.payment),
        )
        .where(Reservation.id == reservation.id)
    )
    assert loaded is not None
    return _serialize_consumer_order(loaded, pickup_code=pickup_code)


def _serialize_consumer_order(
    res: Reservation,
    *,
    pickup_code: str | None = None,
) -> ConsumerOrderItem:
    listing = res.listing
    producer = listing.producer
    co2e_kg = (
        res.carbon_impact_record.estimated_co2e
        if res.reservation_status == "redeemed"
        and is_audited_impact_record(res.carbon_impact_record)
        else None
    )

    return ConsumerOrderItem(
        id=res.id,
        listing_id=res.listing_id,
        food_name=listing.food_name,
        category=listing.category,
        category_label=CATEGORY_LABELS.get(listing.category, listing.category.title()),
        image_url=listing.image_url,
        quantity=res.quantity,
        quantity_unit=res.quantity_unit_snapshot or listing.quantity_unit,
        unit_price=listing.discounted_price,
        total_amount=res.total_amount,
        reservation_status=res.reservation_status,
        pickup_token_status=res.pickup_token.status if res.pickup_token else None,
        pickup_code=pickup_code,
        pickup_start=_ensure_utc(listing.pickup_start),
        pickup_end=_ensure_utc(listing.pickup_end),
        expiry_datetime=_ensure_utc(listing.expiry_datetime),
        estimated_co2e_kg=co2e_kg,
        created_at=_ensure_utc(res.created_at),
        producer_id=producer.id,
        business_name=producer.business_name,
        business_address=producer.address,
        payment_status=res.payment.payment_status if res.payment else None,
        payment_method=res.payment.payment_method if res.payment else None,
        transaction_id=res.payment.transaction_id if res.payment else None,
        is_demo=res.payment.is_demo if res.payment else False,
    )


def list_consumer_orders(
    db: Session,
    user: User,
    *,
    status_filter: str = "all",
) -> list[ConsumerOrderItem]:
    """List consumer's reservations and orders."""
    profile = _require_consumer_profile(user)
    stmt = (
        select(Reservation)
        .options(
            selectinload(Reservation.listing).selectinload(FoodListing.producer),
            selectinload(Reservation.pickup_token),
            selectinload(Reservation.carbon_impact_record),
            selectinload(Reservation.payment),
        )
        .where(Reservation.consumer_id == profile.id)
        .order_by(Reservation.created_at.desc(), Reservation.id.desc())
    )
    if status_filter == "active":
        stmt = stmt.where(Reservation.reservation_status.in_(("pending", "confirmed")))
    elif status_filter != "all":
        stmt = stmt.where(Reservation.reservation_status == status_filter)

    rows = db.scalars(stmt).all()
    return [_serialize_consumer_order(row) for row in rows]


def cancel_consumer_reservation(
    db: Session,
    user: User,
    reservation_id: int,
) -> ConsumerOrderItem:
    """Cancel an active consumer reservation atomically and revoke its pickup token."""
    profile = _require_consumer_profile(user)
    reservation = db.scalar(
        select(Reservation)
        .options(
            selectinload(Reservation.pickup_token),
            selectinload(Reservation.listing),
            selectinload(Reservation.payment),
        )
        .where(
            Reservation.id == reservation_id,
            Reservation.consumer_id == profile.id,
        )
    )
    if reservation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reservation not found.",
        )

    try:
        cancel_reservation_atomic(db, reservation_id=reservation_id)
    except InvalidReservationStateError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if reservation.pickup_token is not None and reservation.pickup_token.status == "active":
        reservation.pickup_token.status = "revoked"
    db.commit()

    loaded = db.scalar(
        select(Reservation)
        .options(
            selectinload(Reservation.listing).selectinload(FoodListing.producer),
            selectinload(Reservation.pickup_token),
            selectinload(Reservation.carbon_impact_record),
            selectinload(Reservation.payment),
        )
        .where(Reservation.id == reservation_id)
    )
    assert loaded is not None
    return _serialize_consumer_order(loaded)


def get_consumer_pickup_ticket(
    db: Session,
    user: User,
    reservation_id: int,
) -> ConsumerPickupTicketResponse:
    """Issue a fresh one-time QR token for an owned, paid reservation."""
    profile = _require_consumer_profile(user)
    db.scalar(
        select(PickupToken)
        .join(Reservation, PickupToken.reservation_id == Reservation.id)
        .where(
            PickupToken.reservation_id == reservation_id,
            Reservation.consumer_id == profile.id,
        )
        .with_for_update(of=PickupToken)
    )
    reservation = db.scalar(
        select(Reservation)
        .options(
            selectinload(Reservation.listing).selectinload(FoodListing.producer),
            selectinload(Reservation.pickup_token),
            selectinload(Reservation.carbon_impact_record),
            selectinload(Reservation.payment),
        )
        .with_for_update()
        .where(
            Reservation.id == reservation_id,
            Reservation.consumer_id == profile.id,
        )
    )
    if reservation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pickup ticket not found.",
        )
    if reservation.reservation_status not in ("confirmed", "redeemed"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pickup ticket is only available after successful payment.",
        )
    if reservation.payment is None or reservation.payment.payment_status != "captured":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A successful payment is required before issuing a pickup ticket.",
        )

    token = reservation.pickup_token
    if reservation.reservation_status == "redeemed":
        if token is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Redeemed pickup ticket record was not found.",
            )
        pickup_code = None
    else:
        now = datetime.now(timezone.utc)
        if (
            _ensure_utc(reservation.listing.pickup_end) <= now
            or _ensure_utc(reservation.listing.expiry_datetime) <= now
        ):
            if token is not None and token.status == "active":
                token.status = "expired"
                db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The pickup window for this ticket has expired.",
            )

        pickup_code = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(pickup_code.encode("utf-8")).hexdigest()
        if token is None:
            token = PickupToken(
                reservation_id=reservation.id,
                token_hash=token_hash,
                expires_at=_ensure_utc(reservation.listing.pickup_end),
                status="active",
            )
            db.add(token)
        else:
            token.token_hash = token_hash
            token.expires_at = _ensure_utc(reservation.listing.pickup_end)
            token.status = "active"
            token.redeemed_at = None
        db.commit()
        db.refresh(token)

    co2e_kg = (
        reservation.carbon_impact_record.estimated_co2e
        if reservation.reservation_status == "redeemed"
        and is_audited_impact_record(reservation.carbon_impact_record)
        else None
    )

    return ConsumerPickupTicketResponse(
        reservation_id=reservation.id,
        food_name=reservation.listing.food_name,
        category=reservation.listing.category,
        quantity=reservation.quantity,
        quantity_unit=reservation.quantity_unit_snapshot or reservation.listing.quantity_unit,
        total_amount=reservation.total_amount,
        reservation_status=reservation.reservation_status,
        ticket_status=token.status,
        pickup_code=pickup_code,
        qr_payload=pickup_code,
        expires_at=_ensure_utc(token.expires_at),
        redeemed_at=_ensure_utc(token.redeemed_at) if token.redeemed_at else None,
        pickup_start=_ensure_utc(reservation.listing.pickup_start),
        pickup_end=_ensure_utc(reservation.listing.pickup_end),
        business_name=reservation.listing.producer.business_name,
        business_address=reservation.listing.producer.address,
        estimated_co2e_kg=co2e_kg,
    )


def list_consumer_favourites(
    db: Session,
    user: User,
) -> list[ConsumerFavouriteProducerItem]:
    """List producer businesses saved to the consumer's favourites."""
    profile = _require_consumer_profile(user)
    _sync_expired_marketplace_listings(db)

    favs = db.scalars(
        select(Favourite)
        .options(selectinload(Favourite.producer))
        .where(Favourite.consumer_id == profile.id)
        .order_by(Favourite.id.desc())
    ).all()

    active_counts_rows = db.execute(
        select(FoodListing.producer_id, func.count(FoodListing.id))
        .where(
            FoodListing.status == "active",
            FoodListing.available_quantity > Decimal("0.00"),
        )
        .group_by(FoodListing.producer_id)
    ).all()
    counts_map = {pid: cnt for pid, cnt in active_counts_rows}

    return [
        ConsumerFavouriteProducerItem(
            producer_id=fav.producer.id,
            business_name=fav.producer.business_name,
            business_type=fav.producer.business_type,
            address=fav.producer.address,
            verification_status=fav.producer.verification_status,
            active_listings_count=counts_map.get(fav.producer.id, 0),
        )
        for fav in favs
    ]


def toggle_consumer_favourite(
    db: Session,
    user: User,
    producer_id: int,
    *,
    force_remove: bool = False,
) -> ConsumerFavouriteToggleResponse:
    """Add or remove a producer from the consumer's favourites."""
    profile = _require_consumer_profile(user)
    producer = db.scalar(select(ProducerProfile).where(ProducerProfile.id == producer_id))
    if producer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producer not found.",
        )

    existing = db.scalar(
        select(Favourite).where(
            Favourite.consumer_id == profile.id,
            Favourite.producer_id == producer_id,
        )
    )

    if existing is not None:
        db.delete(existing)
        db.commit()
        return ConsumerFavouriteToggleResponse(
            producer_id=producer_id,
            is_favourited=False,
            message=f"Removed {producer.business_name} from favourites.",
        )

    if force_remove:
        return ConsumerFavouriteToggleResponse(
            producer_id=producer_id,
            is_favourited=False,
            message=f"{producer.business_name} is not in favourites.",
        )

    db.add(Favourite(consumer_id=profile.id, producer_id=producer_id))
    db.commit()
    return ConsumerFavouriteToggleResponse(
        producer_id=producer_id,
        is_favourited=True,
        message=f"Added {producer.business_name} to favourites.",
    )


def get_consumer_carbon_savings(
    db: Session,
    user: User,
) -> ConsumerCarbonSavingsResponse:
    """Calculate CO2e impact only from this consumer's completed, audited pickups."""
    profile = _require_consumer_profile(user)
    reservations = db.scalars(
        select(Reservation)
        .options(
            selectinload(Reservation.listing),
            selectinload(Reservation.pickup_token),
            selectinload(Reservation.carbon_impact_record),
        )
        .where(
            Reservation.consumer_id == profile.id,
            Reservation.reservation_status == "redeemed",
        )
    ).all()

    redeemed_co2e = Decimal("0.0000")
    total_weight_kg = Decimal("0.000")
    total_units = Decimal("0.00")
    total_money_saved = Decimal("0.00")

    category_map: dict[str, dict] = {}
    for res in reservations:
        listing = res.listing
        record = res.carbon_impact_record
        audited_record = record if is_audited_impact_record(record) else None
        saved_amount = max(
            Decimal("0.00"),
            (listing.original_price - listing.discounted_price) * res.quantity,
        )
        total_money_saved += saved_amount
        total_units += res.quantity
        if audited_record is None:
            continue

        cat = (
            audited_record.food_category
        )
        bucket = category_map.setdefault(
            cat,
            {
                "orders_count": 0,
                "units_rescued": Decimal("0.00"),
                "rescued_weight_kg": Decimal("0.000"),
                "estimated_co2e_kg": Decimal("0.0000"),
            },
        )

        weight_kg = audited_record.rescued_quantity
        co2e = audited_record.estimated_co2e
        total_weight_kg += weight_kg

        redeemed_co2e += co2e

        bucket["orders_count"] += 1
        bucket["units_rescued"] += (
            audited_record.source_quantity
            if audited_record is not None and audited_record.source_quantity is not None
            else res.quantity
        )
        bucket["rescued_weight_kg"] += weight_kg
        bucket["estimated_co2e_kg"] += co2e

    categories = [
        ConsumerCarbonCategoryItem(
            category=cat,
            category_label=CATEGORY_LABELS.get(cat, cat.title()),
            orders_count=data["orders_count"],
            units_rescued=data["units_rescued"],
            rescued_weight_kg=data["rescued_weight_kg"],
            estimated_co2e_kg=data["estimated_co2e_kg"],
        )
        for cat, data in sorted(category_map.items())
    ]

    return ConsumerCarbonSavingsResponse(
        total_co2e_saved_kg=redeemed_co2e.quantize(Decimal("0.01")),
        redeemed_co2e_kg=redeemed_co2e.quantize(Decimal("0.01")),
        pending_co2e_kg=Decimal("0.00"),
        total_food_weight_kg=total_weight_kg.quantize(Decimal("0.01")),
        total_units_rescued=total_units,
        total_orders=len(reservations),
        completed_pickups=len(reservations),
        total_money_saved=total_money_saved.quantize(Decimal("0.01")),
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
            1 for res in reservations if is_audited_impact_record(res.carbon_impact_record)
        ),
        impact_unavailable_count=sum(
            1 for res in reservations if not is_audited_impact_record(res.carbon_impact_record)
        ),
        categories=categories,
        monthly_impact=build_monthly_impact(reservations),
        history=build_consumer_carbon_history(reservations),
    )
