"""Carbon impact calculations, completed-pickup aggregation, and factor catalogue."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.models.impact import CarbonImpactRecord
from app.models.order import Reservation
from app.schemas.carbon import (
    CarbonFactorCatalogResponse,
    CarbonFactorItem,
    CarbonHistoryItem,
    CarbonMonthlyImpactItem,
)
from app.services.carbon_factors import (
    ESTIMATION_BASIS,
    FACTOR_SOURCE,
    FACTOR_SOURCE_URL,
    FACTOR_UNIT,
    FACTOR_VERSION,
    FOOD_EMISSION_FACTORS,
    FoodEmissionFactor,
    get_emission_factor,
    normalize_food_mass_kg,
)


def build_factor_catalog() -> CarbonFactorCatalogResponse:
    """Return the versioned public factor list used by the calculation engine."""
    return CarbonFactorCatalogResponse(
        source=FACTOR_SOURCE,
        source_url=FACTOR_SOURCE_URL,
        version=FACTOR_VERSION,
        estimation_basis=ESTIMATION_BASIS,
        factors=[
            CarbonFactorItem(
                key=factor.key,
                label=factor.label,
                factor_kg_co2e_per_kg=factor.factor,
                unit=FACTOR_UNIT,
            )
            for factor in FOOD_EMISSION_FACTORS.values()
        ],
    )


def estimate_listing_unit_co2e(
    factor_key: str | None,
    quantity_unit: str,
    unit_weight_kg: Decimal | None,
) -> tuple[Decimal, FoodEmissionFactor] | None:
    """Estimate a listing unit only when its factor and mass are both known."""
    factor = get_emission_factor(factor_key)
    if factor is None:
        return None
    mass_kg = normalize_food_mass_kg(Decimal("1"), quantity_unit, unit_weight_kg)
    if mass_kg is None:
        return None
    co2e = (mass_kg * factor.factor).quantize(Decimal("0.0001"))
    return co2e, factor


def record_completed_pickup_impact(
    db: Session,
    reservation: Reservation,
    completed_at: datetime,
) -> CarbonImpactRecord | None:
    """Calculate once for a completed reservation, without guessing missing inputs."""
    existing = reservation.carbon_impact_record
    if existing is not None and existing.emission_factor_version is not None:
        return existing

    quantity_unit = reservation.quantity_unit_snapshot
    food_category = reservation.food_category_snapshot
    if quantity_unit is None or food_category is None:
        return None

    factor = get_emission_factor(reservation.carbon_factor_key_snapshot)
    mass_kg = normalize_food_mass_kg(
        reservation.quantity,
        quantity_unit,
        reservation.unit_weight_kg_snapshot,
    )
    if factor is None or mass_kg is None:
        return None

    estimated_co2e = (mass_kg * factor.factor).quantize(Decimal("0.0001"))
    if existing is None:
        existing = CarbonImpactRecord(
            reservation_id=reservation.id,
            food_category=food_category,
            rescued_quantity=mass_kg,
            quantity_unit="kg",
            emission_factor=factor.factor,
            emission_factor_source=f"{FACTOR_SOURCE}; {FACTOR_SOURCE_URL}",
            estimated_co2e=estimated_co2e,
        )
        db.add(existing)

    existing.food_category = food_category
    existing.rescued_quantity = mass_kg
    existing.quantity_unit = "kg"
    existing.source_quantity = reservation.quantity
    existing.source_quantity_unit = quantity_unit
    existing.food_factor_key = factor.key
    existing.emission_factor = factor.factor
    existing.emission_factor_source = f"{FACTOR_SOURCE}; {FACTOR_SOURCE_URL}"
    existing.emission_factor_version = FACTOR_VERSION
    existing.emission_factor_unit = FACTOR_UNIT
    existing.estimation_basis = ESTIMATION_BASIS
    existing.estimated_co2e = estimated_co2e
    existing.calculation_date = completed_at
    return existing


def is_audited_impact_record(record: CarbonImpactRecord | None) -> bool:
    """Exclude legacy estimates without an auditable factor version."""
    return record is not None and record.emission_factor_version is not None


def build_monthly_impact(
    reservations: list[Reservation],
    *,
    now: datetime | None = None,
) -> list[CarbonMonthlyImpactItem]:
    """Aggregate pickup counts and audited impact records for the last 12 months."""
    current = now or datetime.now(timezone.utc)
    year, month = current.year, current.month
    months: list[tuple[int, int]] = []
    for offset in range(11, -1, -1):
        month_index = year * 12 + month - 1 - offset
        months.append((month_index // 12, month_index % 12 + 1))

    buckets = {
        key: {
            "completed_pickups": 0,
            "food_rescued_kg": Decimal("0.000"),
            "estimated_co2e_kg": Decimal("0.0000"),
        }
        for key in months
    }

    for reservation in reservations:
        if reservation.reservation_status != "redeemed" or reservation.pickup_token is None:
            continue
        redeemed_at = reservation.pickup_token.redeemed_at
        if redeemed_at is None:
            continue
        if redeemed_at.tzinfo is None:
            redeemed_at = redeemed_at.replace(tzinfo=timezone.utc)
        key = (redeemed_at.year, redeemed_at.month)
        bucket = buckets.get(key)
        if bucket is None:
            continue
        bucket["completed_pickups"] += 1
        record = reservation.carbon_impact_record
        if is_audited_impact_record(record):
            bucket["food_rescued_kg"] += record.rescued_quantity
            bucket["estimated_co2e_kg"] += record.estimated_co2e

    return [
        CarbonMonthlyImpactItem(
            month=f"{year:04d}-{month:02d}",
            completed_pickups=buckets[(year, month)]["completed_pickups"],
            food_rescued_kg=buckets[(year, month)]["food_rescued_kg"],
            estimated_co2e_kg=buckets[(year, month)]["estimated_co2e_kg"],
        )
        for year, month in months
    ]


def build_consumer_carbon_history(
    reservations: list[Reservation],
) -> list[CarbonHistoryItem]:
    """Serialize a consumer's completed pickups, including unavailable estimates."""
    history: list[CarbonHistoryItem] = []
    for reservation in reservations:
        token = reservation.pickup_token
        if reservation.reservation_status != "redeemed" or token is None or token.redeemed_at is None:
            continue
        record = reservation.carbon_impact_record
        audited_record = record if is_audited_impact_record(record) else None
        factor = (
            get_emission_factor(audited_record.food_factor_key)
            if audited_record is not None
            else None
        )
        history.append(
            CarbonHistoryItem(
                reservation_id=reservation.id,
                food_name=reservation.listing.food_name,
                food_category=(
                    audited_record.food_category
                    if audited_record is not None
                    else reservation.food_category_snapshot or reservation.listing.category
                ),
                source_quantity=(
                    audited_record.source_quantity
                    if audited_record is not None and audited_record.source_quantity is not None
                    else reservation.quantity
                ),
                source_quantity_unit=(
                    audited_record.source_quantity_unit
                    if audited_record is not None and audited_record.source_quantity_unit is not None
                    else reservation.quantity_unit_snapshot or reservation.listing.quantity_unit
                ),
                rescued_weight_kg=(
                    audited_record.rescued_quantity if audited_record is not None else None
                ),
                estimated_co2e_kg=(
                    audited_record.estimated_co2e if audited_record is not None else None
                ),
                completed_at=token.redeemed_at,
                factor_label=factor.label if factor is not None else None,
            )
        )
    return sorted(history, key=lambda item: item.completed_at, reverse=True)


def get_platform_impact(db: Session) -> dict:
    """Aggregate platform impact exclusively from completed pickup records."""
    reservations = db.scalars(
        select(Reservation)
        .options(
            selectinload(Reservation.listing),
            selectinload(Reservation.pickup_token),
            selectinload(Reservation.carbon_impact_record),
        )
        .where(Reservation.reservation_status == "redeemed")
    ).all()
    audited_records = [
        reservation.carbon_impact_record
        for reservation in reservations
        if is_audited_impact_record(reservation.carbon_impact_record)
    ]
    producer_ids = {
        reservation.listing.producer_id
        for reservation in reservations
        if reservation.listing is not None
    }
    return {
        "total_rescued_food_kg": sum(
            (record.rescued_quantity for record in audited_records),
            Decimal("0.000"),
        ),
        "completed_pickups": len(reservations),
        "estimated_co2e_avoided_kg": sum(
            (record.estimated_co2e for record in audited_records),
            Decimal("0.0000"),
        ),
        "participating_producers": len(producer_ids),
        "impact_estimate_count": len(audited_records),
        "impact_unavailable_count": len(reservations) - len(audited_records),
        "monthly_impact": build_monthly_impact(reservations),
        "emission_factor_source": FACTOR_SOURCE,
        "emission_factor_version": FACTOR_VERSION,
        "estimation_basis": ESTIMATION_BASIS,
        "data_mode": (
            "DEVELOPMENT / SAMPLE DATA"
            if settings.APP_ENV.casefold() in {"development", "dev", "test"}
            else "LIVE DATA"
        ),
    }
