"""Add consumer-saved recipe snapshots.

Revision ID: 0005_saved_recipes
Revises: 0004_carbon_impact_engine
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0005_saved_recipes"
down_revision: Union[str, Sequence[str], None] = "0004_carbon_impact_engine"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "saved_recipes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("recipe_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "recipe_data",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "recipe_hash", name="uq_saved_recipes_user_hash"),
    )
    op.create_index(
        "ix_saved_recipes_user_created",
        "saved_recipes",
        ["user_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_saved_recipes_user_created", table_name="saved_recipes")
    op.drop_table("saved_recipes")
