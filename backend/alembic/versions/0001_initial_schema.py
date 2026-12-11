"""Initial EcoBite PostgreSQL relational schema (11 tables).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("role IN ('consumer', 'producer', 'admin', 'ngo')", name="ck_users_role"),
        sa.CheckConstraint("length(trim(email)) > 0", name="ck_users_email_non_empty"),
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_users_name_non_empty"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_email_lower", "users", [sa.text("lower(email)")], unique=True)
    op.create_index("ix_users_role", "users", ["role"], unique=False)

    op.create_table(
        "ngos",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("organization_name", sa.String(length=200), nullable=False),
        sa.Column("contact", sa.String(length=120), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("verification_status", sa.String(length=32), server_default="pending", nullable=False),
        sa.CheckConstraint(
            "verification_status IN ('pending', 'verified', 'rejected', 'suspended')",
            name="ck_ngos_verification_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_name", name="uq_ngos_organization_name"),
    )
    op.create_index("ix_ngos_verification_status", "ngos", ["verification_status"], unique=False)

    op.create_table(
        "producer_profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("business_name", sa.String(length=180), nullable=False),
        sa.Column("business_type", sa.String(length=64), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column("verification_status", sa.String(length=32), server_default="pending", nullable=False),
        sa.CheckConstraint(
            "business_type IN ('bakery', 'cafe', 'restaurant', 'grocery', 'supermarket', 'other')",
            name="ck_producer_profiles_business_type",
        ),
        sa.CheckConstraint(
            "verification_status IN ('pending', 'verified', 'rejected', 'suspended')",
            name="ck_producer_profiles_verification_status",
        ),
        sa.CheckConstraint("latitude >= -90 AND latitude <= 90", name="ck_producer_latitude_range"),
        sa.CheckConstraint("longitude >= -180 AND longitude <= 180", name="ck_producer_longitude_range"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_producer_profiles_user_id"),
    )
    op.create_index("ix_producer_profiles_coords", "producer_profiles", ["latitude", "longitude"], unique=False)
    op.create_index(
        "ix_producer_profiles_verification_status",
        "producer_profiles",
        ["verification_status"],
        unique=False,
    )

    op.create_table(
        "consumer_profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column(
            "saved_locations",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_consumer_profiles_user_id"),
    )

    op.create_table(
        "food_listings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("producer_id", sa.Integer(), nullable=False),
        sa.Column("food_name", sa.String(length=180), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("image_url", sa.Text(), nullable=True),
        sa.Column("original_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("discounted_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("available_quantity", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("reserved_quantity", sa.Numeric(precision=10, scale=2), server_default="0", nullable=False),
        sa.Column("quantity_unit", sa.String(length=32), nullable=False),
        sa.Column("expiry_datetime", sa.DateTime(timezone=True), nullable=False),
        sa.Column("pickup_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("pickup_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="draft", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("original_price >= 0", name="ck_food_listings_original_price_non_negative"),
        sa.CheckConstraint("discounted_price >= 0", name="ck_food_listings_discounted_price_non_negative"),
        sa.CheckConstraint("discounted_price <= original_price", name="ck_food_listings_discount_lte_original"),
        sa.CheckConstraint("available_quantity >= 0", name="ck_food_listings_available_qty_non_negative"),
        sa.CheckConstraint("reserved_quantity >= 0", name="ck_food_listings_reserved_qty_non_negative"),
        sa.CheckConstraint("pickup_end > pickup_start", name="ck_food_listings_pickup_window_valid"),
        sa.CheckConstraint(
            "status IN ('draft', 'active', 'sold_out', 'expired', 'cancelled')",
            name="ck_food_listings_status",
        ),
        sa.ForeignKeyConstraint(["producer_id"], ["producer_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_food_listings_category", "food_listings", ["category"], unique=False)
    op.create_index("ix_food_listings_producer_status", "food_listings", ["producer_id", "status"], unique=False)
    op.create_index("ix_food_listings_status_pickup_end", "food_listings", ["status", "pickup_end"], unique=False)

    op.create_table(
        "reservations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("consumer_id", sa.Integer(), nullable=False),
        sa.Column("listing_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("total_amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("reservation_status", sa.String(length=32), server_default="pending", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("quantity > 0", name="ck_reservations_quantity_positive"),
        sa.CheckConstraint("total_amount >= 0", name="ck_reservations_total_amount_non_negative"),
        sa.CheckConstraint(
            "reservation_status IN ('pending', 'confirmed', 'redeemed', 'cancelled', 'expired')",
            name="ck_reservations_status",
        ),
        sa.ForeignKeyConstraint(["consumer_id"], ["consumer_profiles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["listing_id"], ["food_listings.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_reservations_consumer_created", "reservations", ["consumer_id", "created_at"], unique=False)
    op.create_index("ix_reservations_listing_status", "reservations", ["listing_id", "reservation_status"], unique=False)

    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("reservation_id", sa.Integer(), nullable=False),
        sa.Column("gateway_order_id", sa.String(length=128), nullable=True),
        sa.Column("gateway_payment_id", sa.String(length=128), nullable=True),
        sa.Column("amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("payment_status", sa.String(length=32), server_default="pending", nullable=False),
        sa.CheckConstraint("amount >= 0", name="ck_payments_amount_non_negative"),
        sa.CheckConstraint(
            "payment_status IN ('pending', 'created', 'authorized', 'captured', 'failed', 'refunded')",
            name="ck_payments_status",
        ),
        sa.ForeignKeyConstraint(["reservation_id"], ["reservations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("gateway_order_id", name="uq_payments_gateway_order_id"),
        sa.UniqueConstraint("gateway_payment_id", name="uq_payments_gateway_payment_id"),
        sa.UniqueConstraint("reservation_id", name="uq_payments_reservation_id"),
    )
    op.create_index("ix_payments_status", "payments", ["payment_status"], unique=False)

    op.create_table(
        "pickup_tokens",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("reservation_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("redeemed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=32), server_default="active", nullable=False),
        sa.CheckConstraint(
            "status IN ('active', 'redeemed', 'expired', 'revoked')",
            name="ck_pickup_tokens_status",
        ),
        sa.ForeignKeyConstraint(["reservation_id"], ["reservations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("reservation_id", name="uq_pickup_tokens_reservation_id"),
        sa.UniqueConstraint("token_hash", name="uq_pickup_tokens_token_hash"),
    )
    op.create_index("ix_pickup_tokens_status_expires", "pickup_tokens", ["status", "expires_at"], unique=False)

    op.create_table(
        "carbon_impact_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("reservation_id", sa.Integer(), nullable=False),
        sa.Column("food_category", sa.String(length=64), nullable=False),
        sa.Column("rescued_quantity", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("quantity_unit", sa.String(length=32), nullable=False),
        sa.Column("emission_factor", sa.Numeric(precision=10, scale=4), nullable=False),
        sa.Column("emission_factor_source", sa.String(length=255), nullable=False),
        sa.Column("estimated_co2e", sa.Numeric(precision=12, scale=4), nullable=False),
        sa.Column(
            "calculation_date",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("rescued_quantity > 0", name="ck_carbon_rescued_qty_positive"),
        sa.CheckConstraint("emission_factor >= 0", name="ck_carbon_emission_factor_non_negative"),
        sa.CheckConstraint("estimated_co2e >= 0", name="ck_carbon_estimated_co2e_non_negative"),
        sa.ForeignKeyConstraint(["reservation_id"], ["reservations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("reservation_id", name="uq_carbon_impact_reservation_id"),
    )
    op.create_index(
        "ix_carbon_impact_category_date",
        "carbon_impact_records",
        ["food_category", "calculation_date"],
        unique=False,
    )

    op.create_table(
        "favourites",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("consumer_id", sa.Integer(), nullable=False),
        sa.Column("producer_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["consumer_id"], ["consumer_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["producer_id"], ["producer_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("consumer_id", "producer_id", name="uq_favourites_consumer_producer"),
    )
    op.create_index("ix_favourites_consumer_id", "favourites", ["consumer_id"], unique=False)
    op.create_index("ix_favourites_producer_id", "favourites", ["producer_id"], unique=False)

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("read_status", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("length(trim(message)) > 0", name="ck_notifications_message_non_empty"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_notifications_user_read_created",
        "notifications",
        ["user_id", "read_status", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_notifications_user_read_created", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("ix_favourites_producer_id", table_name="favourites")
    op.drop_index("ix_favourites_consumer_id", table_name="favourites")
    op.drop_table("favourites")
    op.drop_index("ix_carbon_impact_category_date", table_name="carbon_impact_records")
    op.drop_table("carbon_impact_records")
    op.drop_index("ix_pickup_tokens_status_expires", table_name="pickup_tokens")
    op.drop_table("pickup_tokens")
    op.drop_index("ix_payments_status", table_name="payments")
    op.drop_table("payments")
    op.drop_index("ix_reservations_listing_status", table_name="reservations")
    op.drop_index("ix_reservations_consumer_created", table_name="reservations")
    op.drop_table("reservations")
    op.drop_index("ix_food_listings_status_pickup_end", table_name="food_listings")
    op.drop_index("ix_food_listings_producer_status", table_name="food_listings")
    op.drop_index("ix_food_listings_category", table_name="food_listings")
    op.drop_table("food_listings")
    op.drop_table("consumer_profiles")
    op.drop_index("ix_producer_profiles_verification_status", table_name="producer_profiles")
    op.drop_index("ix_producer_profiles_coords", table_name="producer_profiles")
    op.drop_table("producer_profiles")
    op.drop_index("ix_ngos_verification_status", table_name="ngos")
    op.drop_table("ngos")
    op.drop_index("ix_users_role", table_name="users")
    op.drop_index("ix_users_email_lower", table_name="users")
    op.drop_table("users")
