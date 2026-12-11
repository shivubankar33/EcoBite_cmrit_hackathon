"""Versioned food-production emission factors and quantity normalization."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

FACTOR_SOURCE = "Poore & Nemecek (2018), via Our World in Data"
FACTOR_SOURCE_URL = "https://ourworldindata.org/grapher/ghg-per-kg-poore"
FACTOR_VERSION = "Poore & Nemecek 2018 / OWID 2010 data"
FACTOR_UNIT = "kg CO2e/kg food"
ESTIMATION_BASIS = (
    "Estimated food-production emissions avoided using lifecycle-average factors; "
    "assumes rescued food displaces like-for-like replacement production. "
    "This is an estimate, not a direct measurement, and excludes avoided disposal emissions."
)


@dataclass(frozen=True)
class FoodEmissionFactor:
    key: str
    label: str
    factor: Decimal


FOOD_EMISSION_FACTORS: dict[str, FoodEmissionFactor] = {
    item.key: item
    for item in (
        FoodEmissionFactor("apples", "Apples", Decimal("0.43")),
        FoodEmissionFactor("bananas", "Bananas", Decimal("0.86")),
        FoodEmissionFactor("barley", "Barley", Decimal("1.18")),
        FoodEmissionFactor("beef_beef_herd", "Beef (beef herd)", Decimal("99.48")),
        FoodEmissionFactor("beef_dairy_herd", "Beef (dairy herd)", Decimal("33.30")),
        FoodEmissionFactor("beet_sugar", "Beet sugar", Decimal("1.81")),
        FoodEmissionFactor("berries_grapes", "Berries & grapes", Decimal("1.53")),
        FoodEmissionFactor("brassicas", "Brassicas", Decimal("0.51")),
        FoodEmissionFactor("cane_sugar", "Cane sugar", Decimal("3.20")),
        FoodEmissionFactor("cassava", "Cassava", Decimal("1.32")),
        FoodEmissionFactor("cheese", "Cheese", Decimal("23.88")),
        FoodEmissionFactor("citrus_fruit", "Citrus fruit", Decimal("0.39")),
        FoodEmissionFactor("coffee", "Coffee", Decimal("28.53")),
        FoodEmissionFactor("dark_chocolate", "Dark chocolate", Decimal("46.65")),
        FoodEmissionFactor("eggs", "Eggs", Decimal("4.67")),
        FoodEmissionFactor("fish_farmed", "Fish (farmed)", Decimal("13.63")),
        FoodEmissionFactor("groundnuts", "Groundnuts", Decimal("3.23")),
        FoodEmissionFactor("lamb_mutton", "Lamb & mutton", Decimal("39.72")),
        FoodEmissionFactor("maize", "Maize", Decimal("1.70")),
        FoodEmissionFactor("milk", "Milk", Decimal("3.15")),
        FoodEmissionFactor("nuts", "Nuts", Decimal("0.43")),
        FoodEmissionFactor("oatmeal", "Oatmeal", Decimal("2.48")),
        FoodEmissionFactor("onions_leeks", "Onions & leeks", Decimal("0.50")),
        FoodEmissionFactor("other_fruit", "Other fruit", Decimal("1.05")),
        FoodEmissionFactor("other_pulses", "Other pulses", Decimal("1.79")),
        FoodEmissionFactor("other_vegetables", "Other vegetables", Decimal("0.53")),
        FoodEmissionFactor("peas", "Peas", Decimal("0.98")),
        FoodEmissionFactor("pig_meat", "Pig meat", Decimal("12.31")),
        FoodEmissionFactor("potatoes", "Potatoes", Decimal("0.46")),
        FoodEmissionFactor("poultry_meat", "Poultry meat", Decimal("9.87")),
        FoodEmissionFactor("prawns_farmed", "Prawns (farmed)", Decimal("26.87")),
        FoodEmissionFactor("rice", "Rice", Decimal("4.45")),
        FoodEmissionFactor("root_vegetables", "Root vegetables", Decimal("0.43")),
        FoodEmissionFactor("soy_milk", "Soy milk", Decimal("0.98")),
        FoodEmissionFactor("tofu", "Tofu", Decimal("3.16")),
        FoodEmissionFactor("tomatoes", "Tomatoes", Decimal("2.09")),
        FoodEmissionFactor("wheat_rye", "Wheat & rye", Decimal("1.57")),
        FoodEmissionFactor("wine", "Wine", Decimal("1.79")),
    )
}

MASS_UNIT_TO_KG: dict[str, Decimal] = {
    "kg": Decimal("1"),
    "kilogram": Decimal("1"),
    "kilograms": Decimal("1"),
    "g": Decimal("0.001"),
    "gram": Decimal("0.001"),
    "grams": Decimal("0.001"),
    "lb": Decimal("0.45359237"),
    "lbs": Decimal("0.45359237"),
    "pound": Decimal("0.45359237"),
    "pounds": Decimal("0.45359237"),
    "oz": Decimal("0.028349523125"),
    "ounce": Decimal("0.028349523125"),
    "ounces": Decimal("0.028349523125"),
    "tonne": Decimal("1000"),
    "tonnes": Decimal("1000"),
    "metric ton": Decimal("1000"),
    "metric tons": Decimal("1000"),
}


def normalize_food_mass_kg(
    quantity: Decimal,
    quantity_unit: str,
    unit_weight_kg: Decimal | None,
) -> Decimal | None:
    """Convert a listing quantity into kg, or return None when its mass is unknown."""
    unit = quantity_unit.strip().casefold()
    conversion = MASS_UNIT_TO_KG.get(unit)
    if conversion is not None:
        mass_kg = quantity * conversion
    elif unit_weight_kg is not None and unit_weight_kg > 0:
        mass_kg = quantity * unit_weight_kg
    else:
        return None

    normalized = mass_kg.quantize(Decimal("0.001"))
    return normalized if normalized > 0 else None


def get_emission_factor(factor_key: str | None) -> FoodEmissionFactor | None:
    """Return a known factor by its stable key."""
    if factor_key is None:
        return None
    return FOOD_EMISSION_FACTORS.get(factor_key)
