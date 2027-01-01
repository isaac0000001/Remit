import hmac
import uuid
from decimal import Decimal, InvalidOperation
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.merchant_dependencies import MerchantApiPrincipal, require_merchant_scope
from app.config import settings
from app.database import get_db
from app.merchant_models import MerchantCheckout
from app.models import (
    AccountType,
    EntryDirection,
    LedgerAccount,
    LedgerEntry,
    LedgerStatus,
    LedgerTransaction,
)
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



@router.post("/webhook")
async def merchant_flutterwave_webhook(
    request: Request,
    db: DatabaseSession,
):
    """Verify provider events and update merchant collection status only.

    This endpoint intentionally never invokes the customer-wallet settlement
    function. Merchant ledger posting and merchant payout are separate flows.
    """
    if not settings.FLW_SECRET_HASH:
        raise HTTPException(
            status_code=503,
            detail="Webhook authentication is not configured.",
        )

    received_hash = request.headers.get("verif-hash")
    expected_hash = settings.FLW_SECRET_HASH.get_secret_value()
    if not received_hash or not hmac.compare_digest(received_hash, expected_hash):
        raise HTTPException(status_code=401, detail="Invalid webhook signature.")

    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook payload.") from exc

    event_data = payload.get("data", {}) if isinstance(payload, dict) else {}
    transaction_id = event_data.get("id") if isinstance(event_data, dict) else None
    tx_ref = event_data.get("tx_ref") if isinstance(event_data, dict) else None
    if not transaction_id or not tx_ref:
        return {"received": True}

    if not str(transaction_id).isdigit():
        raise HTTPException(status_code=400, detail="Invalid provider transaction identifier.")

    checkout_result = await db.execute(
        select(MerchantCheckout).where(MerchantCheckout.tx_ref == str(tx_ref))
    )
    checkout_snapshot = checkout_result.scalar_one_or_none()
    if checkout_snapshot is None:
        # Do not disclose whether a merchant reference exists.
        return {"received": True}

    if checkout_snapshot.status == "successful":
        return {"received": True}

    try:
        verified = await FlutterwaveService().verify_payment(str(transaction_id))
        verified_amount = Decimal(str(verified.get("amount", "")))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Provider returned invalid payment verification data.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to verify merchant payment with provider.",
        ) from exc

    verified_id = str(verified.get("id", ""))
    if (
        verified.get("status") != "successful"
        or str(verified.get("tx_ref", "")) != str(tx_ref)
        or verified_id != str(transaction_id)
        or str(verified.get("currency", "")).upper() != checkout_snapshot.currency
        or verified_amount != checkout_snapshot.amount
    ):
        raise HTTPException(
            status_code=400,
            detail="Payment verification did not match the merchant checkout.",
        )

    await db.rollback()
    async with db.begin():
        locked_result = await db.execute(
            select(MerchantCheckout)
            .where(MerchantCheckout.tx_ref == str(tx_ref))
            .with_for_update()
        )
        checkout = locked_result.scalar_one_or_none()
        if checkout is None:
            return {"received": True}
        if checkout.status == "successful":
            return {"received": True}
        if checkout.status != "pending":
            raise HTTPException(
                status_code=409,
                detail="Merchant checkout is not awaiting payment.",
            )
        if checkout.provider_transaction_id not in (None, verified_id):
            raise HTTPException(
                status_code=409,
                detail="Provider transaction is already linked to another payment.",
            )

        # Merchant collections settle to a dedicated merchant liability
        # account. They never credit the merchant owner's personal wallet.
        clearing_code = f"FLUTTERWAVE_MERCHANT_CLEARING:{checkout.currency}"
        await db.execute(
            pg_insert(LedgerAccount)
            .values(
                account_code=clearing_code,
                account_type=AccountType.PAYMENT_CLEARING,
                customer_id=None,
                wallet_id=None,
                merchant_id=None,
                currency=checkout.currency,
                is_active=True,
            )
            .on_conflict_do_nothing(index_elements=["account_code"])
        )
        clearing_result = await db.execute(
            select(LedgerAccount)
            .where(LedgerAccount.account_code == clearing_code)
            .with_for_update()
        )
        clearing_account = clearing_result.scalar_one()
        if not clearing_account.is_active or clearing_account.currency != checkout.currency:
            raise HTTPException(status_code=409, detail="Merchant clearing account is unavailable.")

        merchant_code = f"MERCHANT_BALANCE:{checkout.merchant_id}:{checkout.currency}"
        await db.execute(
            pg_insert(LedgerAccount)
            .values(
                account_code=merchant_code,
                account_type=AccountType.MERCHANT_BALANCE,
                customer_id=None,
                wallet_id=None,
                merchant_id=checkout.merchant_id,
                currency=checkout.currency,
                is_active=True,
            )
            .on_conflict_do_nothing(index_elements=["account_code"])
        )
        merchant_account_result = await db.execute(
            select(LedgerAccount)
            .where(LedgerAccount.account_code == merchant_code)
            .with_for_update()
        )
        merchant_account = merchant_account_result.scalar_one()
        if (
            not merchant_account.is_active
            or merchant_account.currency != checkout.currency
            or merchant_account.merchant_id != checkout.merchant_id
            or merchant_account.account_type != AccountType.MERCHANT_BALANCE
        ):
            raise HTTPException(status_code=409, detail="Merchant balance account is unavailable.")

        ledger_reference = f"MERCHANT_CHECKOUT:{checkout.tx_ref}"
        existing_ledger = await db.execute(
            select(LedgerTransaction)
            .where(LedgerTransaction.reference == ledger_reference)
            .with_for_update()
        )
        if existing_ledger.scalar_one_or_none() is not None:
            raise HTTPException(status_code=409, detail="Merchant settlement ledger reference already exists.")

        ledger_transaction = LedgerTransaction(
            reference=ledger_reference,
            status=LedgerStatus.PENDING,
        )
        db.add(ledger_transaction)
        await db.flush()
        db.add_all(
            [
                LedgerEntry(
                    ledger_transaction_id=ledger_transaction.id,
                    ledger_account_id=clearing_account.id,
                    direction=EntryDirection.DEBIT,
                    amount=checkout.amount,
                    currency=checkout.currency,
                ),
                LedgerEntry(
                    ledger_transaction_id=ledger_transaction.id,
                    ledger_account_id=merchant_account.id,
                    direction=EntryDirection.CREDIT,
                    amount=checkout.amount,
                    currency=checkout.currency,
                ),
            ]
        )
        ledger_transaction.status = LedgerStatus.POSTED
        checkout.status = "successful"
        checkout.provider_transaction_id = verified_id
        await db.flush()

    return {"received": True}
