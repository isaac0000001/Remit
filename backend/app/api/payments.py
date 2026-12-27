import hmac
import uuid
from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_customer
from app.config import settings
from app.database import get_db
from app.models import (
    AccountType,
    Customer,
    EntryDirection,
    LedgerAccount,
    LedgerEntry,
    LedgerStatus,
    LedgerTransaction,
    Wallet,
    WalletStatus,
)
from app.payment_models import Payment, PaymentStatus
from app.payment_schemas import PaymentCreate, PaymentResponse
from app.services.flutterwave import FlutterwaveService

router = APIRouter(prefix="/payments", tags=["Payments"])


def require_payment_collection_enabled() -> None:
    """Fail closed unless payment collection is explicitly enabled."""
    if not settings.FLW_LIVE_PAYMENTS_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Payment collection is not enabled",
        )


@router.post("/checkout", response_model=PaymentResponse)
async def create_checkout(
    data: PaymentCreate,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    # Fail closed in every environment. Preview/staging must never create
    # provider checkout sessions unless the explicit payment switch is enabled.
    if not settings.FLW_LIVE_PAYMENTS_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Live payment collection is not enabled",
        )

    if customer.status.value != "active":
        raise HTTPException(status_code=403, detail="Customer account is not active")

    if not settings.FLW_SECRET_KEY:
        raise HTTPException(status_code=503, detail="Payment provider is not configured")

    currency = data.currency.upper()
    tx_ref = f"REMIT-{uuid.uuid4().hex.upper()}"
    payment = Payment(
        customer_id=customer.id,
        tx_ref=tx_ref,
        amount=data.amount,
        currency=currency,
        status=PaymentStatus.PENDING,
    )
    db.add(payment)
    await db.commit()
    await db.refresh(payment)
    payment_id = payment.id

    try:
        service = FlutterwaveService()
        checkout_url = await service.create_payment(
            tx_ref=tx_ref,
            amount=data.amount,
            currency=currency,
            email=customer.email,
            name=f"{customer.first_name} {customer.last_name}",
            phone_number=customer.phone_number,
        )
        payment.checkout_url = checkout_url
        await db.commit()
        await db.refresh(payment)
    except Exception as exc:
        await db.rollback()
        failed_result = await db.execute(
            select(Payment).where(Payment.id == payment_id)
        )
        failed_payment = failed_result.scalar_one()
        if failed_payment.status == PaymentStatus.PENDING:
            failed_payment.status = PaymentStatus.FAILED
            failed_payment.checkout_url = None
            await db.commit()
        raise HTTPException(
            status_code=502,
            detail="Unable to initialize payment",
        ) from exc

    return PaymentResponse(
        payment_id=payment.id,
        tx_ref=payment.tx_ref,
        amount=payment.amount,
        currency=payment.currency,
        status=payment.status.value,
        checkout_url=payment.checkout_url,
    )


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: UUID,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Payment).where(
            Payment.id == payment_id,
            Payment.customer_id == customer.id,
        )
    )
    payment = result.scalar_one_or_none()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")

    return PaymentResponse(
        payment_id=payment.id,
        tx_ref=payment.tx_ref,
        amount=payment.amount,
        currency=payment.currency,
        status=payment.status.value,
        checkout_url=payment.checkout_url,
    )


async def verify_and_update_payment(
    transaction_id: str,
    tx_ref: str,
    db: AsyncSession,
):
    # Read only the provider reference first; do not hold a database lock
    # while making the network request to Flutterwave.
    result = await db.execute(
        select(Payment).where(Payment.tx_ref == tx_ref)
    )
    payment_snapshot = result.scalar_one_or_none()
    if not payment_snapshot:
        raise HTTPException(status_code=404, detail="Payment reference not found")

    if payment_snapshot.status == PaymentStatus.SUCCESSFUL:
        return payment_snapshot

    expected_amount = payment_snapshot.amount
    expected_currency = payment_snapshot.currency

    if not transaction_id.isdigit():
        raise HTTPException(status_code=400, detail="Invalid transaction identifier")

    await db.rollback()

    try:
        verified = await FlutterwaveService().verify_payment(transaction_id)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to verify payment with provider",
        ) from exc

    try:
        verified_amount = Decimal(str(verified.get("amount", "")))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Provider returned an invalid payment amount",
        ) from exc

    verified_currency = str(verified.get("currency", "")).upper()
    verified_tx_ref = str(verified.get("tx_ref", ""))
    verified_id = str(verified.get("id", ""))

    if (
        verified.get("status") != "successful"
        or verified_tx_ref != tx_ref
        or verified_id != transaction_id
        or verified_currency != expected_currency
        or verified_amount != expected_amount
    ):
        raise HTTPException(
            status_code=400,
            detail="Payment verification did not match the expected amount, currency, reference, or provider transaction",
        )

    # All local settlement writes happen in one transaction. The payment row
    # lock serializes duplicate webhook deliveries for the same payment.
    async with db.begin():
        locked_result = await db.execute(
            select(Payment)
            .where(Payment.tx_ref == tx_ref)
            .with_for_update()
        )
        payment = locked_result.scalar_one_or_none()
        if not payment:
            raise HTTPException(status_code=404, detail="Payment reference not found")

        if payment.status == PaymentStatus.SUCCESSFUL:
            return payment

        if payment.status != PaymentStatus.PENDING:
            raise HTTPException(status_code=409, detail="Payment is not pending")

        # Lock the customer row to serialize wallet creation for this customer.
        customer_result = await db.execute(
            select(Customer)
            .where(Customer.id == payment.customer_id)
            .with_for_update()
        )
        customer = customer_result.scalar_one_or_none()
        if not customer or customer.status.value != "active":
            raise HTTPException(
                status_code=403,
                detail="Customer is not eligible to receive a wallet credit",
            )

        wallet_result = await db.execute(
            select(Wallet)
            .where(
                Wallet.customer_id == customer.id,
                Wallet.currency == payment.currency,
            )
            .with_for_update()
        )
        wallet = wallet_result.scalar_one_or_none()
        if wallet is None:
            wallet = Wallet(
                customer_id=customer.id,
                currency=payment.currency,
                status=WalletStatus.ACTIVE,
            )
            db.add(wallet)
            await db.flush()

        if wallet.status != WalletStatus.ACTIVE:
            raise HTTPException(status_code=403, detail="Customer wallet is not active")

        wallet_account_result = await db.execute(
            select(LedgerAccount)
            .where(LedgerAccount.wallet_id == wallet.id)
            .with_for_update()
        )
        wallet_account = wallet_account_result.scalar_one_or_none()
        if wallet_account is None:
            wallet_account = LedgerAccount(
                account_code=f"WALLET:{wallet.id}",
                account_type=AccountType.CUSTOMER_WALLET,
                customer_id=customer.id,
                wallet_id=wallet.id,
                currency=payment.currency,
                is_active=True,
            )
            db.add(wallet_account)
            await db.flush()

        if not wallet_account.is_active or wallet_account.currency != payment.currency:
            raise HTTPException(status_code=409, detail="Wallet ledger account is unavailable")

        # Ensure the currency's provider-clearing account exists. The unique
        # account_code plus ON CONFLICT makes concurrent first deposits safe.
        clearing_code = f"FLUTTERWAVE_CLEARING:{payment.currency}"
        await db.execute(
            pg_insert(LedgerAccount)
            .values(
                account_code=clearing_code,
                account_type=AccountType.PAYMENT_CLEARING,
                customer_id=None,
                wallet_id=None,
                currency=payment.currency,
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
        if not clearing_account.is_active:
            raise HTTPException(status_code=409, detail="Payment clearing account is inactive")

        ledger_reference = f"FLUTTERWAVE:{payment.tx_ref}"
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
                    amount=payment.amount,
                    currency=payment.currency,
                ),
                LedgerEntry(
                    ledger_transaction_id=ledger_transaction.id,
                    ledger_account_id=wallet_account.id,
                    direction=EntryDirection.CREDIT,
                    amount=payment.amount,
                    currency=payment.currency,
                ),
            ]
        )
        ledger_transaction.status = LedgerStatus.POSTED

        payment.status = PaymentStatus.SUCCESSFUL
        payment.provider_transaction_id = verified_id

        await db.flush()

    await db.refresh(payment)
    return payment


@router.post("/webhook")
async def flutterwave_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    if not settings.FLW_SECRET_HASH:
        raise HTTPException(
            status_code=503,
            detail="Webhook authentication is not configured",
        )

    received_hash = request.headers.get("verif-hash")
    expected_hash = settings.FLW_SECRET_HASH.get_secret_value()
    if not received_hash or not hmac.compare_digest(received_hash, expected_hash):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook payload") from exc

    event_data = payload.get("data", {}) if isinstance(payload, dict) else {}
    transaction_id = event_data.get("id") if isinstance(event_data, dict) else None
    tx_ref = event_data.get("tx_ref") if isinstance(event_data, dict) else None

    if not transaction_id or not tx_ref:
        return {"received": True}

    await verify_and_update_payment(str(transaction_id), str(tx_ref), db)
    return {"received": True}
