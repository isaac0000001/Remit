import uuid
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.merchant_dependencies import MerchantApiPrincipal, require_merchant_scope
from app.config import settings
from app.database import get_db
from app.merchant_models import MerchantCheckout
from app.services.flutterwave import FlutterwaveService

router = APIRouter(prefix="/merchant/v1/checkouts", tags=["Merchant Checkout"])
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]


class CheckoutCreate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=20, decimal_places=8)
    currency: str = Field(min_length=3, max_length=3, pattern="^[A-Za-z]{3}$")
    payer_email: EmailStr
    payer_name: str = Field(min_length=1, max_length=200)


class CheckoutResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    checkout_id: UUID
    tx_ref: str
    amount: Decimal
    currency: str
    status: str
    checkout_url: str | None


@router.post("", response_model=CheckoutResponse, status_code=status.HTTP_201_CREATED)
async def create_merchant_checkout(
    data: CheckoutCreate,
    principal: Annotated[MerchantApiPrincipal, Depends(require_merchant_scope("checkout:create"))],
    db: DatabaseSession,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=100)],
):
    if principal.environment != "live":
        raise HTTPException(status_code=403, detail="Live checkout requires a live API key.")
    if not settings.FLW_LIVE_PAYMENTS_ENABLED:
        raise HTTPException(status_code=503, detail="Merchant payment collection is not enabled.")
    if not settings.FLW_SECRET_KEY or not settings.FLW_REDIRECT_URL:
        raise HTTPException(status_code=503, detail="Payment provider is not configured.")

    currency = data.currency.upper()
    existing_result = await db.execute(
        select(MerchantCheckout).where(
            MerchantCheckout.merchant_id == principal.merchant_id,
            MerchantCheckout.environment == principal.environment,
            MerchantCheckout.idempotency_key == idempotency_key,
        )
    )
    existing = existing_result.scalar_one_or_none()
    if existing:
        same_request = (
            existing.amount == data.amount
            and existing.currency == currency
            and existing.payer_email == str(data.payer_email).lower()
            and existing.payer_name == data.payer_name
        )
        if not same_request:
            raise HTTPException(status_code=409, detail="Idempotency key was already used for a different checkout.")
        if existing.checkout_url:
            return CheckoutResponse(
                checkout_id=existing.id,
                tx_ref=existing.tx_ref,
                amount=existing.amount,
                currency=existing.currency,
                status=existing.status,
                checkout_url=existing.checkout_url,
            )
        raise HTTPException(status_code=409, detail="Checkout with this idempotency key is already being processed.")

    tx_ref = f"RMT-MCH-{uuid.uuid4().hex.upper()}"
    checkout = MerchantCheckout(
        merchant_id=principal.merchant_id,
        environment=principal.environment,
        idempotency_key=idempotency_key,
        tx_ref=tx_ref,
        amount=data.amount,
        currency=currency,
        payer_email=str(data.payer_email).lower(),
        payer_name=data.payer_name.strip(),
        status="pending",
    )
    db.add(checkout)
    await db.commit()
    await db.refresh(checkout)

    try:
        checkout_url = await FlutterwaveService().create_payment(
            tx_ref=tx_ref,
            amount=data.amount,
            currency=currency,
            email=checkout.payer_email,
            name=checkout.payer_name,
        )
    except Exception as exc:
        await db.rollback()
        failed_result = await db.execute(
            select(MerchantCheckout).where(MerchantCheckout.id == checkout.id)
        )
        failed = failed_result.scalar_one()
        if failed.status == "pending":
            failed.status = "failed"
            await db.commit()
        raise HTTPException(status_code=502, detail="Unable to initialize merchant checkout.") from exc

    checkout.checkout_url = checkout_url
    await db.commit()
    await db.refresh(checkout)
    return CheckoutResponse(
        checkout_id=checkout.id,
        tx_ref=checkout.tx_ref,
        amount=checkout.amount,
        currency=checkout.currency,
        status=checkout.status,
        checkout_url=checkout.checkout_url,
    )
