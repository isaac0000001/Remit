import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.models import Base


def utc_now():
    return datetime.now(UTC)


class InternalWalletTransfer(Base):
    """A same-currency transfer between two Remit customer wallets."""

    __tablename__ = "internal_wallet_transfers"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_internal_wallet_transfer_amount_positive"),
        CheckConstraint("length(currency) = 3", name="ck_internal_wallet_transfer_currency_length"),
        UniqueConstraint("sender_customer_id", "idempotency_key", name="uq_internal_wallet_transfer_idempotency"),
        UniqueConstraint("ledger_reference", name="uq_internal_wallet_transfer_ledger_reference"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sender_customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    recipient_customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    sender_wallet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("wallets.id"), nullable=False)
    recipient_wallet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("wallets.id"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(100), nullable=False)
    ledger_reference: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
