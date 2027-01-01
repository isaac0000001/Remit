from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.internal_transfer_models import InternalWalletTransfer
from app.models import Customer, CustomerStatus, LedgerAccount, Wallet, WalletStatus
from app.services.ledger import LedgerService


def remit_id_for(customer_id: UUID) -> str:
    """Stable public identifier; does not expose email or phone details."""
    return f"RM{customer_id.hex.upper()}"


def customer_id_from_remit_id(value: str) -> UUID:
    normalized = value.strip().upper()
    if len(normalized) != 34 or not normalized.startswith("RM"):
        raise HTTPException(status_code=404, detail="Remit recipient not found.")
    try:
        return UUID(hex=normalized[2:])
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Remit recipient not found.") from exc


async def create_internal_transfer(
    db: AsyncSession,
    sender: Customer,
    *,
    recipient_remit_id: str,
    sender_wallet_id: UUID,
    amount: Decimal,
    idempotency_key: str,
) -> InternalWalletTransfer:
    if sender.status != CustomerStatus.ACTIVE or not sender.email_verified:
        raise HTTPException(status_code=403, detail="An active, verified customer account is required.")
    if not amount.is_finite() or amount <= 0 or amount.as_tuple().exponent < -8:
        raise HTTPException(status_code=400, detail="Amount must be positive with no more than 8 decimal places.")

    recipient_id = customer_id_from_remit_id(recipient_remit_id)
    if recipient_id == sender.id:
        raise HTTPException(status_code=400, detail="You cannot transfer funds to your own account.")

    recipient_result = await db.execute(select(Customer).where(Customer.id == recipient_id))
    recipient = recipient_result.scalar_one_or_none()
    if recipient is None or recipient.status != CustomerStatus.ACTIVE or not recipient.email_verified:
        raise HTTPException(status_code=404, detail="Remit recipient not found.")

    sender_wallet_result = await db.execute(
        select(Wallet).where(Wallet.id == sender_wallet_id, Wallet.customer_id == sender.id)
    )
    sender_wallet = sender_wallet_result.scalar_one_or_none()
    if sender_wallet is None:
        raise HTTPException(status_code=404, detail="Source wallet not found.")
    if sender_wallet.status != WalletStatus.ACTIVE:
        raise HTTPException(status_code=403, detail="Source wallet is not active.")

    recipient_wallet_result = await db.execute(
        select(Wallet).where(
            Wallet.customer_id == recipient.id,
            Wallet.currency == sender_wallet.currency,
            Wallet.status == WalletStatus.ACTIVE,
        )
    )
    recipient_wallet = recipient_wallet_result.scalar_one_or_none()
    if recipient_wallet is None:
        raise HTTPException(status_code=409, detail="Recipient does not have an active wallet in this currency.")

    accounts_result = await db.execute(
        select(LedgerAccount).where(
            LedgerAccount.wallet_id.in_([sender_wallet.id, recipient_wallet.id]),
            LedgerAccount.is_active.is_(True),
        )
    )
    accounts = {account.wallet_id: account for account in accounts_result.scalars().all()}
    sender_account = accounts.get(sender_wallet.id)
    recipient_account = accounts.get(recipient_wallet.id)
    if sender_account is None or recipient_account is None:
        raise HTTPException(status_code=409, detail="Wallet ledger is not available.")

    existing_result = await db.execute(
        select(InternalWalletTransfer).where(
            InternalWalletTransfer.sender_customer_id == sender.id,
            InternalWalletTransfer.idempotency_key == idempotency_key,
        )
    )
    existing = existing_result.scalar_one_or_none()
    if existing is not None:
        if (
            existing.recipient_customer_id != recipient.id
            or existing.sender_wallet_id != sender_wallet.id
            or existing.amount != amount
            or existing.currency != sender_wallet.currency
        ):
            raise HTTPException(status_code=409, detail="Idempotency key was already used for a different transfer.")
        transfer = existing
    else:
        transfer = InternalWalletTransfer(
            sender_customer_id=sender.id,
            recipient_customer_id=recipient.id,
            sender_wallet_id=sender_wallet.id,
            recipient_wallet_id=recipient_wallet.id,
            amount=amount,
            currency=sender_wallet.currency,
            idempotency_key=idempotency_key,
            ledger_reference=f"IWT:{UUID(int=__import__('uuid').uuid4().int)}",
            status="pending",
        )
        db.add(transfer)
        try:
            await db.commit()
            await db.refresh(transfer)
        except IntegrityError:
            await db.rollback()
            duplicate_result = await db.execute(
                select(InternalWalletTransfer).where(
                    InternalWalletTransfer.sender_customer_id == sender.id,
                    InternalWalletTransfer.idempotency_key == idempotency_key,
                )
            )
            transfer = duplicate_result.scalar_one_or_none()
            if transfer is None or transfer.recipient_customer_id != recipient.id or transfer.sender_wallet_id != sender_wallet.id or transfer.amount != amount:
                raise HTTPException(status_code=409, detail="Idempotency key was already used for a different transfer.")

    if transfer.status == "completed":
        return transfer
    if transfer.status != "pending":
        raise HTTPException(status_code=409, detail="Transfer cannot be retried in its current state.")

    await LedgerService.post_transaction(
        db=db,
        reference=transfer.ledger_reference,
        entries=[
            {
                "account_id": sender_account.id,
                "direction": "debit",
                "amount": amount,
                "currency": sender_wallet.currency,
            },
            {
                "account_id": recipient_account.id,
                "direction": "credit",
                "amount": amount,
                "currency": recipient_wallet.currency,
            },
        ],
        minimum_balances={sender_account.id: amount},
    )

    transfer_result = await db.execute(
        select(InternalWalletTransfer).where(InternalWalletTransfer.id == transfer.id)
    )
    transfer = transfer_result.scalar_one()
    transfer.status = "completed"
    transfer.completed_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(transfer)
    return transfer
