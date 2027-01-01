import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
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


class Merchant(Base):
    __tablename__ = "merchants"

    __table_args__ = (
        CheckConstraint("length(country) = 2", name="ck_merchant_country_length"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id"), nullable=False, index=True
    )
    legal_name: Mapped[str] = mapped_column(String(200), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending_kyb", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class MerchantApiKey(Base):
    __tablename__ = "merchant_api_keys"

    __table_args__ = (
        CheckConstraint("environment IN ('test', 'live')", name="ck_merchant_api_key_environment"),
        CheckConstraint("length(secret_digest) = 64", name="ck_merchant_api_key_digest_length"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    merchant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("merchants.id"), nullable=False, index=True)
    key_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    environment: Mapped[str] = mapped_column(String(4), nullable=False)
    secret_digest: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    scopes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class MerchantCheckout(Base):
    """A merchant collection intent, deliberately separate from customer wallet payments."""

    __tablename__ = "merchant_checkouts"

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_merchant_checkout_amount_positive"),
        CheckConstraint("length(currency) = 3", name="ck_merchant_checkout_currency_length"),
        CheckConstraint(
            "environment IN ('test', 'live')",
            name="ck_merchant_checkout_environment",
        ),
        UniqueConstraint(
            "merchant_id",
            "environment",
            "idempotency_key",
            name="uq_merchant_checkout_idempotency",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    merchant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("merchants.id"), nullable=False, index=True)
    environment: Mapped[str] = mapped_column(String(4), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(100), nullable=False)
    tx_ref: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    payer_email: Mapped[str] = mapped_column(String(255), nullable=False)
    payer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    checkout_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    provider_transaction_id: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class MerchantRefund(Base):
    """Merchant refund request; provider execution is deliberately separate."""

    __tablename__ = "merchant_refunds"

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_merchant_refund_amount_positive"),
        CheckConstraint("length(currency) = 3", name="ck_merchant_refund_currency_length"),
        CheckConstraint(
            "environment IN ('test', 'live')",
            name="ck_merchant_refund_environment",
        ),
        CheckConstraint(
            "status IN ('requested', 'approved', 'authorized', 'rejected', 'processing', 'succeeded', 'failed')",
            name="ck_merchant_refund_status",
        ),
        UniqueConstraint(
            "merchant_id",
            "environment",
            "idempotency_key",
            name="uq_merchant_refund_idempotency",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    merchant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("merchants.id"), nullable=False, index=True)
    checkout_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("merchant_checkouts.id"), nullable=False, index=True)
    environment: Mapped[str] = mapped_column(String(4), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(100), nullable=False)
    refund_ref: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="requested", nullable=False)
    reviewed_by_admin_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("admin_users.id"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    authorized_by_admin_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("admin_users.id"), nullable=True
    )
    authorized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
