"""Create internal Remit wallet transfers.

Revision ID: 20270101_0007
Revises: 20270101_0006
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20270101_0007"
down_revision: Union[str, None] = "20270101_0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "internal_wallet_transfers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("sender_customer_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_customer_id", sa.Uuid(), nullable=False),
        sa.Column("sender_wallet_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_wallet_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.Numeric(20, 8), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("idempotency_key", sa.String(length=100), nullable=False),
        sa.Column("ledger_reference", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("amount > 0", name="ck_internal_wallet_transfer_amount_positive"),
        sa.CheckConstraint("length(currency) = 3", name="ck_internal_wallet_transfer_currency_length"),
        sa.ForeignKeyConstraint(["sender_customer_id"], ["customers.id"]),
        sa.ForeignKeyConstraint(["recipient_customer_id"], ["customers.id"]),
        sa.ForeignKeyConstraint(["sender_wallet_id"], ["wallets.id"]),
        sa.ForeignKeyConstraint(["recipient_wallet_id"], ["wallets.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sender_customer_id", "idempotency_key", name="uq_internal_wallet_transfer_idempotency"),
        sa.UniqueConstraint("ledger_reference", name="uq_internal_wallet_transfer_ledger_reference"),
    )
    op.create_index("ix_internal_wallet_transfers_sender_customer_id", "internal_wallet_transfers", ["sender_customer_id"])
    op.create_index("ix_internal_wallet_transfers_recipient_customer_id", "internal_wallet_transfers", ["recipient_customer_id"])


def downgrade() -> None:
    op.drop_index("ix_internal_wallet_transfers_recipient_customer_id", table_name="internal_wallet_transfers")
    op.drop_index("ix_internal_wallet_transfers_sender_customer_id", table_name="internal_wallet_transfers")
    op.drop_table("internal_wallet_transfers")
