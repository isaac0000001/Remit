from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.merchant_dependencies import MerchantApiPrincipal, require_merchant_scope
from app.database import get_db
from app.merchant_models import Merchant, MerchantCheckout, MerchantRefund

router = APIRouter(prefix="/merchant/v1/refunds", tags=["Merchant Refunds"])
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]
RESERVED_REFUND_STATUSES = ("requested", "approved", "authorized", "processing", "succeeded")


class RefundCreate(BaseModel):
    checkout_id: UUID
    amount: Decimal = Field(gt=0, max_digits=20, decimal_places=8)
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Refund reason must contain at least three characters.")
        return cleaned


class RefundResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    refund_id: UUID
    refund_ref: str
    checkout_id: UUID
    amount: Decimal
    currency: str
    reason: str
    status: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
    reviewed_at: datetime | None = None
    authorized_at: datetime | None = None


@router.post("", response_model=RefundResponse, status_code=status.HTTP_201_CREATED)
async def create_merchant_refund(
    data: RefundCreate,
    principal: Annotated[
        MerchantApiPrincipal,
        Depends(require_merchant_scope("refunds:create", expected_environment="live")),
    ],
    db: DatabaseSession,
    idempotency_key: Annotated[
        str, Header(alias="Idempotency-Key", min_length=8, max_length=100)
    ],
):
    # Serialize refund creation per merchant so idempotency remains safe
    # even when concurrent requests target different checkouts.
    await db.execute(
        select(Merchant)
        .where(Merchant.id == principal.merchant_id)
        .with_for_update()
    )

    existing_result = await db.execute(
        select(MerchantRefund).where(
            MerchantRefund.merchant_id == principal.merchant_id,
            MerchantRefund.environment == principal.environment,
            MerchantRefund.idempotency_key == idempotency_key,
        )
    )
    existing = existing_result.scalar_one_or_none()
    if existing is not None:
        same_request = (
            existing.checkout_id == data.checkout_id
            and existing.amount == data.amount
            and existing.reason == data.reason.strip()
        )
        if not same_request:
            raise HTTPException(
                status_code=409,
                detail="Idempotency key was already used for a different refund.",
            )
        return RefundResponse(
            refund_id=existing.id,
            refund_ref=existing.refund_ref,
            checkout_id=existing.checkout_id,
            amount=existing.amount,
            currency=existing.currency,
            reason=existing.reason,
            status=existing.status,
            created_at=existing.created_at,
            updated_at=existing.updated_at,
            reviewed_at=existing.reviewed_at,
            authorized_at=existing.authorized_at,
        )

    checkout_result = await db.execute(
        select(MerchantCheckout)
        .where(
            MerchantCheckout.id == data.checkout_id,
            MerchantCheckout.merchant_id == principal.merchant_id,
            MerchantCheckout.environment == principal.environment,
        )
        .with_for_update()
    )
    checkout = checkout_result.scalar_one_or_none()
    if checkout is None:
        raise HTTPException(status_code=404, detail="Merchant checkout not found.")
    if checkout.status != "successful":
        raise HTTPException(
            status_code=409,
            detail="Only successful merchant checkouts can be refunded.",
        )

    # Recheck after locking the checkout: concurrent requests using the same
    # idempotency key may both have missed the initial lookup.
    concurrent_result = await db.execute(
        select(MerchantRefund).where(
            MerchantRefund.merchant_id == principal.merchant_id,
            MerchantRefund.environment == principal.environment,
            MerchantRefund.idempotency_key == idempotency_key,
        )
    )
    concurrent_existing = concurrent_result.scalar_one_or_none()
    if concurrent_existing is not None:
        same_request = (
            concurrent_existing.checkout_id == data.checkout_id
            and concurrent_existing.amount == data.amount
            and concurrent_existing.reason == data.reason.strip()
        )
        if not same_request:
            raise HTTPException(
                status_code=409,
                detail="Idempotency key was already used for a different refund.",
            )
        return RefundResponse(
            refund_id=concurrent_existing.id,
            refund_ref=concurrent_existing.refund_ref,
            checkout_id=concurrent_existing.checkout_id,
            amount=concurrent_existing.amount,
            currency=concurrent_existing.currency,
            reason=concurrent_existing.reason,
            status=concurrent_existing.status,
            created_at=concurrent_existing.created_at,
            updated_at=concurrent_existing.updated_at,
            reviewed_at=concurrent_existing.reviewed_at,
            authorized_at=concurrent_existing.authorized_at,
        )

    reserved_result = await db.execute(
        select(func.coalesce(func.sum(MerchantRefund.amount), 0)).where(
            MerchantRefund.checkout_id == checkout.id,
            MerchantRefund.status.in_(RESERVED_REFUND_STATUSES),
        )
    )
    already_reserved = Decimal(str(reserved_result.scalar_one()))
    if already_reserved + data.amount > checkout.amount:
        raise HTTPException(
            status_code=409,
            detail="Refund amount exceeds the remaining refundable checkout amount.",
        )

    refund = MerchantRefund(
        merchant_id=principal.merchant_id,
        checkout_id=checkout.id,
        environment=principal.environment,
        idempotency_key=idempotency_key,
        refund_ref=f"RMT-REF-{uuid4().hex.upper()}",
        amount=data.amount,
        currency=checkout.currency,
        reason=data.reason.strip(),
        status="requested",
    )
    db.add(refund)
    await db.flush()
    return RefundResponse(
        refund_id=refund.id,
        refund_ref=refund.refund_ref,
        checkout_id=refund.checkout_id,
        amount=refund.amount,
        currency=refund.currency,
        reason=refund.reason,
        status=refund.status,
        created_at=refund.created_at,
        updated_at=refund.updated_at,
        reviewed_at=refund.reviewed_at,
        authorized_at=refund.authorized_at,
    )


@router.get("", response_model=list[RefundResponse])
async def list_merchant_refunds(
    principal: Annotated[
        MerchantApiPrincipal,
        Depends(require_merchant_scope("refunds:read", expected_environment="live")),
    ],
    db: DatabaseSession,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
):
    result = await db.execute(
        select(MerchantRefund)
        .where(
            MerchantRefund.merchant_id == principal.merchant_id,
            MerchantRefund.environment == principal.environment,
        )
        .order_by(MerchantRefund.created_at.desc(), MerchantRefund.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return [
        RefundResponse(
            refund_id=refund.id,
            refund_ref=refund.refund_ref,
            checkout_id=refund.checkout_id,
            amount=refund.amount,
            currency=refund.currency,
            reason=refund.reason,
            status=refund.status,
            created_at=refund.created_at,
            updated_at=refund.updated_at,
            reviewed_at=refund.reviewed_at,
            authorized_at=refund.authorized_at,
        )
        for refund in result.scalars().all()
    ]


@router.get("/{refund_id}", response_model=RefundResponse)
async def get_merchant_refund(
    refund_id: UUID,
    principal: Annotated[
        MerchantApiPrincipal,
        Depends(require_merchant_scope("refunds:read", expected_environment="live")),
    ],
    db: DatabaseSession,
):
    """Return one refund's lifecycle to its owning merchant only."""
    result = await db.execute(
        select(MerchantRefund).where(
            MerchantRefund.id == refund_id,
            MerchantRefund.merchant_id == principal.merchant_id,
            MerchantRefund.environment == principal.environment,
        )
    )
    refund = result.scalar_one_or_none()
    if refund is None:
        raise HTTPException(status_code=404, detail="Merchant refund not found.")
    return RefundResponse(
        refund_id=refund.id,
        refund_ref=refund.refund_ref,
        checkout_id=refund.checkout_id,
        amount=refund.amount,
        currency=refund.currency,
        reason=refund.reason,
        status=refund.status,
        created_at=refund.created_at,
        updated_at=refund.updated_at,
        reviewed_at=refund.reviewed_at,
        authorized_at=refund.authorized_at,
    )
