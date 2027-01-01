"""Add segregated merchant balance ledger accounts.

Revision ID: 20270101_0008
Revises: 20270101_0007
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20270101_0008"
down_revision: Union[str, None] = "20270101_0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("ledger_accounts", sa.Column("merchant_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_ledger_accounts_merchant_id_merchants",
        "ledger_accounts",
        "merchants",
        ["merchant_id"],
        ["id"],
    )
    op.create_index("ix_ledger_accounts_merchant_id", "ledger_accounts", ["merchant_id"])


def downgrade() -> None:
    op.drop_index("ix_ledger_accounts_merchant_id", table_name="ledger_accounts")
    op.drop_constraint("fk_ledger_accounts_merchant_id_merchants", "ledger_accounts", type_="foreignkey")
    op.drop_column("ledger_accounts", "merchant_id")
