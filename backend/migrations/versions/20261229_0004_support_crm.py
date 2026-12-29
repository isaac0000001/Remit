"""Add support CRM cases, append-only events and notes.

Revision ID: 20261229_0004
Revises: 20261222_0003
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261229_0004"
down_revision: Union[str, None] = "20261222_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "support_cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("reference", sa.String(24), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False),
        sa.Column("transfer_id", sa.Uuid(), nullable=True),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("subject", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("channel", sa.String(30), nullable=False),
        sa.Column("assigned_admin_id", sa.Uuid(), nullable=True),
        sa.Column("resolution_code", sa.String(60), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"]),
        sa.ForeignKeyConstraint(["transfer_id"], ["transfers.id"]),
        sa.ForeignKeyConstraint(["assigned_admin_id"], ["admin_users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("reference"),
    )
    op.create_index("ix_support_cases_reference", "support_cases", ["reference"], unique=True)
    op.create_index("ix_support_cases_customer_id", "support_cases", ["customer_id"])
    op.create_index("ix_support_cases_transfer_id", "support_cases", ["transfer_id"])
    op.create_index("ix_support_cases_assigned_admin_id", "support_cases", ["assigned_admin_id"])
    op.create_index("ix_support_cases_queue", "support_cases", ["status", "priority", "updated_at"])
    op.create_index("ix_support_cases_customer_created", "support_cases", ["customer_id", "created_at"])

    op.create_table(
        "support_case_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("actor_admin_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(40), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["support_cases.id"]),
        sa.ForeignKeyConstraint(["actor_admin_id"], ["admin_users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_support_case_events_case_id", "support_case_events", ["case_id"])
    op.create_index("ix_support_case_events_actor_admin_id", "support_case_events", ["actor_admin_id"])
    op.create_index("ix_support_case_events_case_created", "support_case_events", ["case_id", "created_at"])

    op.create_table(
        "support_case_notes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("author_admin_id", sa.Uuid(), nullable=False),
        sa.Column("visibility", sa.String(20), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["case_id"], ["support_cases.id"]),
        sa.ForeignKeyConstraint(["author_admin_id"], ["admin_users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_support_case_notes_case_id", "support_case_notes", ["case_id"])
    op.create_index("ix_support_case_notes_author_admin_id", "support_case_notes", ["author_admin_id"])
    op.create_index("ix_support_case_notes_case_created", "support_case_notes", ["case_id", "created_at"])


def downgrade() -> None:
    op.drop_table("support_case_notes")
    op.drop_table("support_case_events")
    op.drop_table("support_cases")
