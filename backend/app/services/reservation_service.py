"""Transactional reservation and inventory management helpers."""

from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal
from typing import Iterator

from sqlalchemy import case, select, update
from sqlalchemy.orm import Session

from app.models.impact import Notification
from app.models.listing import FoodListing
from app.models.order import Reservation
from app.models.user import ConsumerProfile, ProducerProfile, User


class ReservationError(Exception):
    """Base domain error for reservation operations."""


class ListingNotFoundError(ReservationError):
    """Raised when the target food listing does not exist."""


class ConsumerNotFoundError(ReservationError):
    """Raised when the target consumer profile does not exist."""


class ListingUnavailableError(ReservationError):
    """Raised when a listing is not active for reservation."""


class InsufficientInventoryError(ReservationError):
    """Raised when requested quantity exceeds available quantity."""


class InvalidQuantityError(ReservationError):
    """Raised when reservation quantity is non-positive."""


class InvalidReservationStateError(ReservationError):
    """Raised when a reservation cannot transition from its current state."""


@contextmanager
def transaction_scope(db: Session) -> Iterator[None]:
    """Run operations inside a committed transaction or savepoint."""
    if db.in_transaction():
        with db.begin_nested():
            yield
    else:
        with db.begin():
            yield


def create_reservation_atomic(
    db: Session,
    *,
    consumer_id: int,
    listing_id: int,
    quantity: Decimal | int | str,
    notify_producer: bool = True,
) -> Reservation:
    """Atomically reserve listing inventory and create a reservation without overselling."""
    qty = Decimal(str(quantity)).quantize(Decimal("0.01"))
    if qty <= Decimal("0.00"):
        raise InvalidQuantityError("Reservation quantity must be greater than zero.")

    with transaction_scope(db):
        consumer_exists = db.scalar(
            select(ConsumerProfile.id).where(ConsumerProfile.id == consumer_id)
        )
        if consumer_exists is None:
            raise ConsumerNotFoundError(f"Consumer profile {consumer_id} does not exist.")

        listing_stmt = select(FoodListing).where(FoodListing.id == listing_id)
        if db.bind is not None and db.bind.dialect.name == "postgresql":
            listing_stmt = listing_stmt.with_for_update()

        listing = db.scalar(listing_stmt)
        if listing is None:
            raise ListingNotFoundError(f"Food listing {listing_id} does not exist.")

        if listing.status != "active":
            raise ListingUnavailableError(
                f"Food listing {listing_id} is '{listing.status}', not 'active'."
            )

        producer_is_active = db.scalar(
            select(User.is_active)
            .join(ProducerProfile, ProducerProfile.user_id == User.id)
            .where(ProducerProfile.id == listing.producer_id)
        )
        if not producer_is_active:
            raise ListingUnavailableError("The producer account is not active.")

        if listing.available_quantity < qty:
            raise InsufficientInventoryError(
                f"Requested {qty}, but only {listing.available_quantity} remaining."
            )

        update_stmt = (
            update(FoodListing)
            .where(
                FoodListing.id == listing_id,
                FoodListing.status == "active",
                FoodListing.available_quantity >= qty,
            )
            .values(
                available_quantity=FoodListing.available_quantity - qty,
                reserved_quantity=FoodListing.reserved_quantity + qty,
                status=case(
                    (FoodListing.available_quantity - qty == Decimal("0.00"), "sold_out"),
                    else_=FoodListing.status,
                ),
            )
        )
        result = db.execute(update_stmt)
        if result.rowcount != 1:
            raise InsufficientInventoryError("Concurrent update exhausted listing inventory.")

        total_amount = (listing.discounted_price * qty).quantize(Decimal("0.01"))
        reservation = Reservation(
            consumer_id=consumer_id,
            listing_id=listing_id,
            quantity=qty,
            food_category_snapshot=listing.category,
            quantity_unit_snapshot=listing.quantity_unit,
            unit_weight_kg_snapshot=listing.unit_weight_kg,
            carbon_factor_key_snapshot=listing.carbon_factor_key,
            total_amount=total_amount,
            reservation_status="pending",
        )
        db.add(reservation)
        producer_user_id = db.scalar(
            select(ProducerProfile.user_id).where(ProducerProfile.id == listing.producer_id)
        )
        if notify_producer and producer_user_id is not None:
            db.add(
                Notification(
                    user_id=producer_user_id,
                    message=(
                        f"New reservation for {qty} {listing.quantity_unit} of "
                        f"{listing.food_name} (₹{total_amount})."
                    ),
                )
            )
        db.flush()

    db.refresh(reservation)
    return reservation


def cancel_reservation_atomic(db: Session, *, reservation_id: int) -> Reservation:
    """Atomically cancel a pending/confirmed reservation and restore listing inventory."""
    with transaction_scope(db):
        res_stmt = select(Reservation).where(Reservation.id == reservation_id)
        if db.bind is not None and db.bind.dialect.name == "postgresql":
            res_stmt = res_stmt.with_for_update()

        reservation = db.scalar(res_stmt)
        if reservation is None:
            raise ReservationError(f"Reservation {reservation_id} does not exist.")

        if reservation.reservation_status not in ("pending", "confirmed"):
            raise InvalidReservationStateError(
                f"Cannot cancel reservation in '{reservation.reservation_status}' status."
            )

        restore_stmt = (
            update(FoodListing)
            .where(
                FoodListing.id == reservation.listing_id,
                FoodListing.reserved_quantity >= reservation.quantity,
            )
            .values(
                available_quantity=FoodListing.available_quantity + reservation.quantity,
                reserved_quantity=FoodListing.reserved_quantity - reservation.quantity,
                status=case(
                    (FoodListing.status == "sold_out", "active"),
                    else_=FoodListing.status,
                ),
            )
        )
        restore_result = db.execute(restore_stmt)
        if restore_result.rowcount != 1:
            raise ReservationError("Failed to restore listing inventory safely.")

        reservation.reservation_status = "cancelled"
        db.flush()

    db.refresh(reservation)
    return reservation
