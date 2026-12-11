"""Pydantic response schemas for carbon factors and impact history."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class CarbonFactorItem(BaseModel):
    key: str
    label: str
    factor_kg_co2e_per_kg: Decimal
    unit: str


class CarbonFactorCatalogResponse(BaseModel):
    source: str
    source_url: str
    version: str
    estimation_basis: str
    factors: list[CarbonFactorItem]


class CarbonMonthlyImpactItem(BaseModel):
    month: str
    completed_pickups: int
    food_rescued_kg: Decimal
    estimated_co2e_kg: Decimal


class CarbonHistoryItem(BaseModel):
    reservation_id: int
    food_name: str
    food_category: str
    source_quantity: Decimal
    source_quantity_unit: str
    rescued_weight_kg: Decimal | None
    estimated_co2e_kg: Decimal | None
    completed_at: datetime
    factor_label: str | None
