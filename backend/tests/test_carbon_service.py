from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from app.services.carbon_factors import (
    FACTOR_UNIT,
    FACTOR_VERSION,
    get_emission_factor,
    normalize_food_mass_kg,
)
from app.services.carbon_service import (
    estimate_listing_unit_co2e,
    record_completed_pickup_impact,
)


class RecordingSession:
    def __init__(self) -> None:
        self.added = []

    def add(self, item) -> None:
        self.added.append(item)


def test_documented_factors_differ_by_food_type_and_use_kg_units() -> None:
    apple_factor = get_emission_factor("apples")
    beef_factor = get_emission_factor("beef_beef_herd")

    assert apple_factor is not None
    assert beef_factor is not None
    assert apple_factor.factor == Decimal("0.43")
    assert beef_factor.factor == Decimal("99.48")
    assert FACTOR_UNIT == "kg CO2e/kg food"


def test_normalizes_mass_units_and_measured_pack_weight() -> None:
    assert normalize_food_mass_kg(Decimal("1000"), "g", None) == Decimal("1.000")
    assert normalize_food_mass_kg(Decimal("2"), "lb", None) == Decimal("0.907")
    assert normalize_food_mass_kg(Decimal("3"), "pack", Decimal("0.2500")) == Decimal("0.750")
    assert normalize_food_mass_kg(Decimal("3"), "pack", None) is None


def test_completed_pickup_records_source_version_and_known_calculation() -> None:
    reservation = SimpleNamespace(
        id=42,
        quantity=Decimal("1000.00"),
        food_category_snapshot="fruits",
        quantity_unit_snapshot="g",
        unit_weight_kg_snapshot=None,
        carbon_factor_key_snapshot="apples",
        carbon_impact_record=None,
    )
    db = RecordingSession()
    completed_at = datetime.now(timezone.utc)

    record = record_completed_pickup_impact(db, reservation, completed_at)

    assert record is not None
    assert record.rescued_quantity == Decimal("1.000")
    assert record.emission_factor == Decimal("0.43")
    assert record.estimated_co2e == Decimal("0.4300")
    assert record.emission_factor_version == FACTOR_VERSION
    assert record.source_quantity_unit == "g"
    assert record.quantity_unit == "kg"
    assert db.added == [record]


def test_unknown_food_mass_does_not_create_an_impact_value() -> None:
    reservation = SimpleNamespace(
        id=43,
        quantity=Decimal("2.00"),
        food_category_snapshot="bakery",
        quantity_unit_snapshot="box",
        unit_weight_kg_snapshot=None,
        carbon_factor_key_snapshot="wheat_rye",
        carbon_impact_record=None,
    )
    db = RecordingSession()

    assert record_completed_pickup_impact(db, reservation, datetime.now(timezone.utc)) is None
    assert not db.added
    assert estimate_listing_unit_co2e("wheat_rye", "box", None) is None
