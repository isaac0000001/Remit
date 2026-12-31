"""Add merchant organisations and one-way API credential metadata.

Revision ID: 20261231_0005
Revises: 20261229_0004
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261231_0005"
down_revision: Union[str, None] = "20261229_0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "merchants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_customer_id", sa.Uuid(), nullable=False),
        sa.Column("legal_name", sa.String(length=200), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("country", sa.String(length=2), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("length(country) = 2", name="ck_merchant_country_length"),
        sa.ForeignKeyConstraint(["owner_customer_id"], ["customers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_merchants_owner_customer_id", "merchants", ["owner_customer_id"])
    op.create_table(
        "merchant_api_keys",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("merchant_id", sa.Uuid(), nullable=False),
        sa.Column("key_id", sa.String(length=32), nullable=False),
        sa.Column("environment", sa.String(length=4), nullable=False),
        sa.Column("secret_digest", sa.String(length=64), nullable=False),
        sa.Column("scopes", sa.JSON(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("environment IN ('test', 'live')", name="ck_merchant_api_key_environment"),
        sa.CheckConstraint("length(secret_digest) = 64", name="ck_merchant_api_key_digest_length"),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("secret_digest"),
    )
    op.create_index("ix_merchant_api_keys_merchant_id", "merchant_api_keys", ["merchant_id"])
    op.create_index("ix_merchant_api_keys_key_id", "merchant_api_keys", ["key_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_merchant_api_keys_key_id", table_name="merchant_api_keys")
    op.drop_index("ix_merchant_api_keys_merchant_id", table_name="merchant_api_keys")
    op.drop_table("merchant_api_keys")
    op.drop_index("ix_merchants_owner_customer_id", table_name="merchants")
    op.drop_table("merchants")
