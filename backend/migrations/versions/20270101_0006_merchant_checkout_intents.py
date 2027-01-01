"""Create isolated merchant checkout intents.

Revision ID: 20270101_0006
Revises: 20261231_0005
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20270101_0006"
down_revision: Union[str, None] = "20261231_0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "merchant_checkouts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("merchant_id", sa.Uuid(), nullable=False),
        sa.Column("environment", sa.String(length=4), nullable=False),
        sa.Column("idempotency_key", sa.String(length=100), nullable=False),
        sa.Column("tx_ref", sa.String(length=120), nullable=False),
        sa.Column("amount", sa.Numeric(20, 8), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("payer_email", sa.String(length=255), nullable=False),
        sa.Column("payer_name", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("checkout_url", sa.String(length=1000), nullable=True),
        sa.Column("provider_transaction_id", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_merchant_checkout_amount_positive"),
        sa.CheckConstraint("length(currency) = 3", name="ck_merchant_checkout_currency_length"),
        sa.CheckConstraint("environment IN ('test', 'live')", name="ck_merchant_checkout_environment"),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tx_ref"),
        sa.UniqueConstraint("provider_transaction_id"),
        sa.UniqueConstraint("merchant_id", "environment", "idempotency_key", name="uq_merchant_checkout_idempotency"),
    )
    op.create_index("ix_merchant_checkouts_merchant_id", "merchant_checkouts", ["merchant_id"])
    op.create_index("ix_merchant_checkouts_tx_ref", "merchant_checkouts", ["tx_ref"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_merchant_checkouts_tx_ref", table_name="merchant_checkouts")
    op.drop_index("ix_merchant_checkouts_merchant_id", table_name="merchant_checkouts")
    op.drop_table("merchant_checkouts")
