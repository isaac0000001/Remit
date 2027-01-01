import os
import uuid
from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import admin_models as _admin_models  # noqa: F401
from app import beneficiary_models as _beneficiary_models  # noqa: F401
from app import merchant_models as _merchant_models  # noqa: F401
from app.internal_transfer_models import InternalWalletTransfer
from app.models import (
    AccountType,
    Base,
    Customer,
    CustomerStatus,
    EntryDirection,
    LedgerAccount,
    LedgerEntry,
    LedgerStatus,
    LedgerTransaction,
    Wallet,
    WalletStatus,
)
from app.services.internal_transfers import create_internal_transfer, remit_id_for
from app.services.ledger import LedgerService


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def db_session():
    database_url = os.environ["TEST_DATABASE_URL"]
    engine = create_async_engine(database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)
    try:
        async with session_factory() as session:
            yield session
    finally:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
        await engine.dispose()


async def make_customer(session, label):
    customer = Customer(
        email=f"{label}-{uuid.uuid4().hex}@example.test",
        password_hash="not-used",
        first_name=label,
        last_name="Test",
        country="NG",
        status=CustomerStatus.ACTIVE,
        email_verified=True,
    )
    session.add(customer)
    await session.commit()
    return customer


async def make_wallet(session, customer, currency="EUR"):
    wallet = Wallet(customer_id=customer.id, currency=currency, status=WalletStatus.ACTIVE)
    session.add(wallet)
    await session.flush()
    account = LedgerAccount(
        account_code=f"WALLET:{wallet.id}",
        account_type=AccountType.CUSTOMER_WALLET,
        customer_id=customer.id,
        wallet_id=wallet.id,
        currency=currency,
        is_active=True,
    )
    session.add(account)
    await session.commit()
    return wallet, account


async def fund_wallet(session, wallet_account_id, amount):
    # Re-load by primary key: service commits may expire ORM instances held by
    # the caller, so the helper must not read attributes from a stale instance.
    wallet_account = await session.get(LedgerAccount, wallet_account_id)
    assert wallet_account is not None
    currency = wallet_account.currency
    clearing = LedgerAccount(
        account_code=f"TEST:CLEARING:{uuid.uuid4().hex}",
        account_type=AccountType.PAYMENT_CLEARING,
        currency=currency,
        is_active=True,
    )
    session.add(clearing)
    await session.commit()
    await LedgerService.post_transaction(
        session,
        f"TEST:FUND:{uuid.uuid4().hex}",
        [
            {"account_id": clearing.id, "direction": "debit", "amount": amount, "currency": currency},
            {"account_id": wallet_account_id, "direction": "credit", "amount": amount, "currency": currency},
        ],
    )


@pytest.mark.anyio
async def test_internal_transfer_posts_balanced_entries_and_is_idempotent(db_session):
    sender = await make_customer(db_session, "sender")
    recipient = await make_customer(db_session, "recipient")
    sender_wallet, sender_account = await make_wallet(db_session, sender)
    recipient_wallet, recipient_account = await make_wallet(db_session, recipient)
    sender_id, sender_wallet_id = sender.id, sender_wallet.id
    recipient_id, recipient_wallet_id = recipient.id, recipient_wallet.id
    await fund_wallet(db_session, sender_account.id, Decimal("100.00"))

    transfer = await create_internal_transfer(
        db_session, sender,
        recipient_remit_id=remit_id_for(recipient.id),
        sender_wallet_id=sender_wallet.id,
        amount=Decimal("25.00"),
        idempotency_key="internal-transfer-001",
    )
    assert transfer.status == "completed"

    duplicate = await create_internal_transfer(
        db_session, sender,
        recipient_remit_id=remit_id_for(recipient.id),
        sender_wallet_id=sender_wallet.id,
        amount=Decimal("25.00"),
        idempotency_key="internal-transfer-001",
    )
    assert duplicate.id == transfer.id

    sender_balance = await LedgerService.get_wallet_balance(db_session, sender_id, sender_wallet_id)
    recipient_balance = await LedgerService.get_wallet_balance(db_session, recipient_id, recipient_wallet_id)
    assert sender_balance["balance"] == Decimal("75.00000000")
    assert recipient_balance["balance"] == Decimal("25.00000000")

    ledger_result = await db_session.execute(
        select(LedgerTransaction).where(LedgerTransaction.reference == transfer.ledger_reference)
    )
    ledger_transaction = ledger_result.scalar_one()
    entries_result = await db_session.execute(
        select(LedgerEntry).where(LedgerEntry.ledger_transaction_id == ledger_transaction.id)
    )
    entries = entries_result.scalars().all()
    assert len(entries) == 2
    assert sum((e.amount for e in entries if e.direction == EntryDirection.DEBIT), Decimal(0)) == Decimal("25.00000000")
    assert sum((e.amount for e in entries if e.direction == EntryDirection.CREDIT), Decimal(0)) == Decimal("25.00000000")
    count_result = await db_session.execute(
        select(func.count()).select_from(LedgerTransaction).where(LedgerTransaction.reference == transfer.ledger_reference)
    )
    assert count_result.scalar_one() == 1


@pytest.mark.anyio
async def test_insufficient_funds_leaves_recoverable_pending_transfer(db_session):
    sender = await make_customer(db_session, "sender")
    recipient = await make_customer(db_session, "recipient")
    sender_wallet, sender_account = await make_wallet(db_session, sender)
    sender_account_id = sender_account.id
    sender_wallet_id = sender_wallet.id
    sender_id = sender.id
    recipient_id = recipient.id
    recipient_wallet, _ = await make_wallet(db_session, recipient)
    recipient_wallet_id = recipient_wallet.id
    recipient_remit_id = remit_id_for(recipient_id)

    with pytest.raises(HTTPException) as error:
        await create_internal_transfer(
            db_session, sender,
            recipient_remit_id=recipient_remit_id,
            sender_wallet_id=sender_wallet_id,
            amount=Decimal("10.00"),
            idempotency_key="internal-transfer-retry",
        )
    assert error.value.status_code == 409
    # Reset the session after the expected ledger rejection before retrying.
    await db_session.rollback()

    pending_result = await db_session.execute(
        select(InternalWalletTransfer).where(InternalWalletTransfer.idempotency_key == "internal-transfer-retry")
    )
    pending = pending_result.scalar_one()
    pending_id = pending.id
    assert pending.status == "pending"
    assert await db_session.scalar(select(func.count()).select_from(LedgerTransaction)) == 0

    await fund_wallet(db_session, sender_account_id, Decimal("20.00"))
    sender = await db_session.get(Customer, sender_id)
    assert sender is not None
    retried = await create_internal_transfer(
        db_session, sender,
        recipient_remit_id=recipient_remit_id,
        sender_wallet_id=sender_wallet_id,
        amount=Decimal("10.00"),
        idempotency_key="internal-transfer-retry",
    )
    assert retried.id == pending_id
    assert retried.status == "completed"
    recipient_balance = await LedgerService.get_wallet_balance(db_session, recipient_id, recipient_wallet_id)
    assert recipient_balance["balance"] == Decimal("10.00000000")


@pytest.mark.anyio
async def test_idempotency_key_cannot_be_reused_for_different_amount(db_session):
    sender = await make_customer(db_session, "sender")
    recipient = await make_customer(db_session, "recipient")
    sender_wallet, sender_account = await make_wallet(db_session, sender)
    await make_wallet(db_session, recipient)
    await fund_wallet(db_session, sender_account.id, Decimal("50.00"))

    await create_internal_transfer(
        db_session, sender,
        recipient_remit_id=remit_id_for(recipient.id),
        sender_wallet_id=sender_wallet.id,
        amount=Decimal("10.00"),
        idempotency_key="internal-transfer-conflict",
    )
    with pytest.raises(HTTPException) as error:
        await create_internal_transfer(
            db_session, sender,
            recipient_remit_id=remit_id_for(recipient.id),
            sender_wallet_id=sender_wallet.id,
            amount=Decimal("11.00"),
            idempotency_key="internal-transfer-conflict",
        )
    assert error.value.status_code == 409
