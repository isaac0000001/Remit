"""Add merchant refund intents with idempotency and amount constraints.

Revision ID: 20270101_0009
Revises: 20270101_0008
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20270101_0009"
down_revision: Union[str, None] = "20270101_0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "merchant_refunds",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("merchant_id", sa.Uuid(), nullable=False),
        sa.Column("checkout_id", sa.Uuid(), nullable=False),
        sa.Column("environment", sa.String(length=4), nullable=False),
        sa.Column("idempotency_key", sa.String(length=100), nullable=False),
        sa.Column("refund_ref", sa.String(length=120), nullable=False),
        sa.Column("amount", sa.Numeric(20, 8), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_merchant_refund_amount_positive"),
        sa.CheckConstraint("length(currency) = 3", name="ck_merchant_refund_currency_length"),
        sa.CheckConstraint("environment IN ('test', 'live')", name="ck_merchant_refund_environment"),
        sa.CheckConstraint(
            "status IN ('requested', 'approved', 'rejected', 'processing', 'succeeded', 'failed')",
            name="ck_merchant_refund_status",
        ),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"]),
        sa.ForeignKeyConstraint(["checkout_id"], ["merchant_checkouts.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("refund_ref"),
        sa.UniqueConstraint(
            "merchant_id", "environment", "idempotency_key",
            name="uq_merchant_refund_idempotency",
        ),
    )
    op.create_index("ix_merchant_refunds_merchant_id", "merchant_refunds", ["merchant_id"])
    op.create_index("ix_merchant_refunds_checkout_id", "merchant_refunds", ["checkout_id"])


def downgrade() -> None:
    op.drop_index("ix_merchant_refunds_checkout_id", table_name="merchant_refunds")
    op.drop_index("ix_merchant_refunds_merchant_id", table_name="merchant_refunds")
    op.drop_table("merchant_refunds")
