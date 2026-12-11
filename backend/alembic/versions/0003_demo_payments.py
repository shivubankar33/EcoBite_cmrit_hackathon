"""Store EcoBite demo payment method and transaction metadata.

Revision ID: 0003_demo_payments
Revises: 0002_revoked_tokens
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_demo_payments"
down_revision: Union[str, Sequence[str], None] = "0002_revoked_tokens"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("payments", sa.Column("transaction_id", sa.String(length=64), nullable=True))
    op.add_column("payments", sa.Column("payment_method", sa.String(length=32), nullable=True))
    op.add_column(
        "payments",
        sa.Column("is_demo", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.create_unique_constraint("uq_payments_transaction_id", "payments", ["transaction_id"])
    op.create_check_constraint(
        "ck_payments_method",
        "payments",
        "payment_method IS NULL OR payment_method IN ('upi_demo', 'card_demo')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_payments_method", "payments", type_="check")
    op.drop_constraint("uq_payments_transaction_id", "payments", type_="unique")
    op.drop_column("payments", "is_demo")
    op.drop_column("payments", "payment_method")
    op.drop_column("payments", "transaction_id")
