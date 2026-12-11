"""Add measured food weights and auditable carbon calculation metadata.

Revision ID: 0004_carbon_impact_engine
Revises: 0003_demo_payments
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_carbon_impact_engine"
down_revision: Union[str, Sequence[str], None] = "0003_demo_payments"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("food_listings", sa.Column("unit_weight_kg", sa.Numeric(10, 4), nullable=True))
    op.add_column("food_listings", sa.Column("carbon_factor_key", sa.String(length=64), nullable=True))

    op.add_column(
        "reservations",
        sa.Column("food_category_snapshot", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "reservations",
        sa.Column("quantity_unit_snapshot", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "reservations",
        sa.Column("unit_weight_kg_snapshot", sa.Numeric(10, 4), nullable=True),
    )
    op.add_column(
        "reservations",
        sa.Column("carbon_factor_key_snapshot", sa.String(length=64), nullable=True),
    )

    op.add_column(
        "carbon_impact_records",
        sa.Column("source_quantity", sa.Numeric(10, 2), nullable=True),
    )
    op.add_column(
        "carbon_impact_records",
        sa.Column("source_quantity_unit", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "carbon_impact_records",
        sa.Column("food_factor_key", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "carbon_impact_records",
        sa.Column("emission_factor_version", sa.String(length=128), nullable=True),
    )
    op.add_column(
        "carbon_impact_records",
        sa.Column("emission_factor_unit", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "carbon_impact_records",
        sa.Column("estimation_basis", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("carbon_impact_records", "estimation_basis")
    op.drop_column("carbon_impact_records", "emission_factor_unit")
    op.drop_column("carbon_impact_records", "emission_factor_version")
    op.drop_column("carbon_impact_records", "food_factor_key")
    op.drop_column("carbon_impact_records", "source_quantity_unit")
    op.drop_column("carbon_impact_records", "source_quantity")
    op.drop_column("reservations", "carbon_factor_key_snapshot")
    op.drop_column("reservations", "unit_weight_kg_snapshot")
    op.drop_column("reservations", "quantity_unit_snapshot")
    op.drop_column("reservations", "food_category_snapshot")
    op.drop_column("food_listings", "carbon_factor_key")
    op.drop_column("food_listings", "unit_weight_kg")
