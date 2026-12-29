import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.models import Base


def utc_now():
    return datetime.now(UTC)


class SupportCaseStatus(str, enum.Enum):
    NEW = "new"
    TRIAGED = "triaged"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    WAITING_FOR_CUSTOMER = "waiting_for_customer"
    WAITING_FOR_PARTNER = "waiting_for_partner"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"


class SupportCasePriority(str, enum.Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class SupportCase(Base):
    __tablename__ = "support_cases"
    __table_args__ = (
        Index("ix_support_cases_queue", "status", "priority", "updated_at"),
        Index("ix_support_cases_customer_created", "customer_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    reference: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    transfer_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("transfers.id"), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    subject: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[SupportCaseStatus] = mapped_column(Enum(SupportCaseStatus, native_enum=False), default=SupportCaseStatus.NEW, nullable=False)
    priority: Mapped[SupportCasePriority] = mapped_column(Enum(SupportCasePriority, native_enum=False), default=SupportCasePriority.NORMAL, nullable=False)
    channel: Mapped[str] = mapped_column(String(30), default="admin", nullable=False)
    assigned_admin_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("admin_users.id"), nullable=True, index=True)
    resolution_code: Mapped[str | None] = mapped_column(String(60), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SupportCaseEvent(Base):
    __tablename__ = "support_case_events"
    __table_args__ = (Index("ix_support_case_events_case_created", "case_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("support_cases.id"), nullable=False, index=True)
    actor_admin_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("admin_users.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class SupportCaseNote(Base):
    __tablename__ = "support_case_notes"
    __table_args__ = (Index("ix_support_case_notes_case_created", "case_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("support_cases.id"), nullable=False, index=True)
    author_admin_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("admin_users.id"), nullable=False, index=True)
    visibility: Mapped[str] = mapped_column(String(20), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
