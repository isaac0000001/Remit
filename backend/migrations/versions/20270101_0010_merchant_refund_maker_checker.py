"""Add maker-checker controls to merchant refund intents.

Revision ID: 20270101_0010
Revises: 20270101_0009
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20270101_0010"
down_revision: Union[str, None] = "20270101_0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_merchant_refund_status", "merchant_refunds", type_="check")
    op.create_check_constraint(
        "ck_merchant_refund_status",
        "merchant_refunds",
        "status IN ('requested', 'approved', 'authorized', 'rejected', 'processing', 'succeeded', 'failed')",
    )
    op.add_column(
        "merchant_refunds",
        sa.Column("reviewed_by_admin_id", sa.Uuid(), nullable=True),
    )
    op.add_column(
        "merchant_refunds",
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "merchant_refunds",
        sa.Column("review_reason", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "merchant_refunds",
        sa.Column("authorized_by_admin_id", sa.Uuid(), nullable=True),
    )
    op.add_column(
        "merchant_refunds",
        sa.Column("authorized_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_merchant_refunds_reviewed_by_admin",
        "merchant_refunds",
        "admin_users",
        ["reviewed_by_admin_id"],
        ["id"],
    )
    op.create_foreign_key(
        "fk_merchant_refunds_authorized_by_admin",
        "merchant_refunds",
        "admin_users",
        ["authorized_by_admin_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_merchant_refunds_authorized_by_admin", "merchant_refunds", type_="foreignkey"
    )
    op.drop_constraint(
        "fk_merchant_refunds_reviewed_by_admin", "merchant_refunds", type_="foreignkey"
    )
    op.drop_column("merchant_refunds", "authorized_at")
    op.drop_column("merchant_refunds", "authorized_by_admin_id")
    op.drop_column("merchant_refunds", "review_reason")
    op.drop_column("merchant_refunds", "reviewed_at")
    op.drop_column("merchant_refunds", "reviewed_by_admin_id")
    op.drop_constraint("ck_merchant_refund_status", "merchant_refunds", type_="check")
    op.create_check_constraint(
        "ck_merchant_refund_status",
        "merchant_refunds",
        "status IN ('requested', 'approved', 'rejected', 'processing', 'succeeded', 'failed')",
    )
