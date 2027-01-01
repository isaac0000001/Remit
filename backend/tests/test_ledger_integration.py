import os
import uuid
from decimal import Decimal

import pytest

from app import admin_models as _admin_models  # noqa: F401
from app import beneficiary_models as _beneficiary_models  # noqa: F401
from app import merchant_models as _merchant_models  # noqa: F401
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.compliance_models import KYCRecord  # noqa: F401
from app.payment_models import Payment  # noqa: F401
from app.models import (
    AccountType,
    Customer,
    CustomerStatus,
    EntryDirection,
    LedgerAccount,
    LedgerEntry,
    LedgerStatus,
    LedgerTransaction,
    Base,
)
from app.services.ledger import LedgerService


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def db_session():
    database_url = os.environ["TEST_DATABASE_URL"]
    engine = create_async_engine(database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
        autoflush=False,
    )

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


async def create_active_customer(session):
    customer = Customer(
        email=f"{uuid.uuid4().hex}@example.test",
        password_hash="not-used-in-this-test",
        first_name="Test",
        last_name="Customer",
        country="NG",
        status=CustomerStatus.ACTIVE,
        email_verified=True,
    )
    session.add(customer)
    await session.commit()
    return customer


@pytest.mark.anyio
async def test_wallet_creation_works_after_authentication_query(db_session):
    customer = await create_active_customer(db_session)

    # Simulate get_current_customer() starting SQLAlchemy's implicit
    # transaction before the wallet service is called by the route.
    await db_session.execute(
        select(Customer).where(Customer.id == customer.id)
    )
    assert db_session.in_transaction()

    wallet = await LedgerService.create_customer_wallet(
        db_session,
        customer,
        "eur",
    )

    assert wallet.currency == "EUR"
    account_result = await db_session.execute(
        select(LedgerAccount).where(LedgerAccount.wallet_id == wallet.id)
    )
    account = account_result.scalar_one()
    assert account.account_type == AccountType.CUSTOMER_WALLET
    assert account.customer_id == customer.id


@pytest.mark.anyio
async def test_ledger_posting_is_balanced_and_idempotent_after_auth_query(db_session):
    customer = await create_active_customer(db_session)
    debit_account = LedgerAccount(
        account_code=f"TEST:CLEARING:{uuid.uuid4().hex}",
        account_type=AccountType.PAYMENT_CLEARING,
        currency="EUR",
        is_active=True,
    )
    credit_account = LedgerAccount(
        account_code=f"TEST:WALLET:{uuid.uuid4().hex}",
        account_type=AccountType.CUSTOMER_WALLET,
        customer_id=customer.id,
        currency="EUR",
        is_active=True,
    )
    db_session.add_all([debit_account, credit_account])
    await db_session.commit()

    # Simulate the authenticated route's earlier customer lookup.
    await db_session.execute(
        select(Customer).where(Customer.id == customer.id)
    )
    assert db_session.in_transaction()

    reference = f"TEST:{uuid.uuid4().hex}"
    entries = [
        {
            "account_id": debit_account.id,
            "direction": "debit",
            "amount": Decimal("15.25"),
            "currency": "EUR",
        },
        {
            "account_id": credit_account.id,
            "direction": "credit",
            "amount": Decimal("15.25"),
            "currency": "EUR",
        },
    ]

    transaction = await LedgerService.post_transaction(
        db_session,
        reference,
        entries,
    )
    assert transaction.status == LedgerStatus.POSTED

    duplicate = await LedgerService.post_transaction(
        db_session,
        reference,
        entries,
    )
    assert duplicate.id == transaction.id

    count_result = await db_session.execute(
        select(func.count()).select_from(LedgerEntry).where(
            LedgerEntry.ledger_transaction_id == transaction.id
        )
    )
    assert count_result.scalar_one() == 2

    debit_total = await db_session.execute(
        select(func.sum(LedgerEntry.amount)).where(
            LedgerEntry.ledger_transaction_id == transaction.id,
            LedgerEntry.direction == EntryDirection.DEBIT,
        )
    )
    credit_total = await db_session.execute(
        select(func.sum(LedgerEntry.amount)).where(
            LedgerEntry.ledger_transaction_id == transaction.id,
            LedgerEntry.direction == EntryDirection.CREDIT,
        )
    )
    assert debit_total.scalar_one() == credit_total.scalar_one() == Decimal("15.25000000")


@pytest.mark.anyio
async def test_ledger_rejects_unbalanced_transaction(db_session):
    from fastapi import HTTPException

    debit_account = LedgerAccount(
        account_code=f"TEST:DEBIT:{uuid.uuid4().hex}",
        account_type=AccountType.PAYMENT_CLEARING,
        currency="EUR",
        is_active=True,
    )
    credit_account = LedgerAccount(
        account_code=f"TEST:CREDIT:{uuid.uuid4().hex}",
        account_type=AccountType.CUSTOMER_WALLET,
        currency="EUR",
        is_active=True,
    )
    db_session.add_all([debit_account, credit_account])
    await db_session.commit()

    with pytest.raises(HTTPException) as error:
        await LedgerService.post_transaction(
            db_session,
            f"TEST:{uuid.uuid4().hex}",
            [
                {
                    "account_id": debit_account.id,
                    "direction": "debit",
                    "amount": "10.00",
                    "currency": "EUR",
                },
                {
                    "account_id": credit_account.id,
                    "direction": "credit",
                    "amount": "9.00",
                    "currency": "EUR",
                },
            ],
        )

    assert getattr(error.value, "status_code", None) == 400


@pytest.mark.anyio
async def test_verified_flutterwave_payment_credits_wallet_once(
    db_session,
    monkeypatch,
):
    from app.api import payments as payments_api
    from app.payment_models import Payment, PaymentStatus

    customer = await create_active_customer(db_session)
    payment = Payment(
        customer_id=customer.id,
        tx_ref=f"REMIT-{uuid.uuid4().hex.upper()}",
        amount=Decimal("42.50"),
        currency="EUR",
        status=PaymentStatus.PENDING,
    )
    db_session.add(payment)
    await db_session.commit()
    payment_id = payment.id
    tx_ref = payment.tx_ref

    class FakeFlutterwaveService:
        async def verify_payment(self, transaction_id):
            return {
                "id": transaction_id,
                "tx_ref": tx_ref,
                "status": "successful",
                "amount": "42.50",
                "currency": "EUR",
            }

    monkeypatch.setattr(
        payments_api,
        "FlutterwaveService",
        FakeFlutterwaveService,
    )

    settled = await payments_api.verify_and_update_payment(
        "987654321",
        tx_ref,
        db_session,
    )

    assert settled.status == PaymentStatus.SUCCESSFUL
    assert settled.provider_transaction_id == "987654321"

    ledger_result = await db_session.execute(
        select(LedgerTransaction).where(
            LedgerTransaction.reference == f"FLUTTERWAVE:{tx_ref}"
        )
    )
    ledger_transaction = ledger_result.scalar_one()
    assert ledger_transaction.status == LedgerStatus.POSTED

    entries_result = await db_session.execute(
        select(LedgerEntry).where(
            LedgerEntry.ledger_transaction_id == ledger_transaction.id
        )
    )
    entries = entries_result.scalars().all()
    assert len(entries) == 2
    assert sum(
        (entry.amount for entry in entries if entry.direction == EntryDirection.DEBIT),
        Decimal(0),
    ) == Decimal("42.50000000")
    assert sum(
        (entry.amount for entry in entries if entry.direction == EntryDirection.CREDIT),
        Decimal(0),
    ) == Decimal("42.50000000")

    # A repeated provider notification must not create a second credit.
    repeated = await payments_api.verify_and_update_payment(
        "987654321",
        tx_ref,
        db_session,
    )
    assert repeated.id == settled.id

    count_result = await db_session.execute(
        select(func.count()).select_from(LedgerTransaction).where(
            LedgerTransaction.reference == f"FLUTTERWAVE:{tx_ref}"
        )
    )
    assert count_result.scalar_one() == 1


@pytest.mark.anyio
async def test_flutterwave_amount_mismatch_does_not_credit_wallet(
    db_session,
    monkeypatch,
):
    from fastapi import HTTPException

    from app.api import payments as payments_api
    from app.payment_models import Payment, PaymentStatus

    customer = await create_active_customer(db_session)
    payment = Payment(
        customer_id=customer.id,
        tx_ref=f"REMIT-{uuid.uuid4().hex.upper()}",
        amount=Decimal("42.50"),
        currency="EUR",
        status=PaymentStatus.PENDING,
    )
    db_session.add(payment)
    await db_session.commit()
    payment_id = payment.id
    tx_ref = payment.tx_ref

    class FakeFlutterwaveService:
        async def verify_payment(self, transaction_id):
            return {
                "id": transaction_id,
                "tx_ref": tx_ref,
                "status": "successful",
                "amount": "4.25",
                "currency": "EUR",
            }

    monkeypatch.setattr(
        payments_api,
        "FlutterwaveService",
        FakeFlutterwaveService,
    )

    with pytest.raises(HTTPException) as error:
        await payments_api.verify_and_update_payment(
            "123456789",
            tx_ref,
            db_session,
        )

    assert error.value.status_code == 400

    await db_session.rollback()
    payment_result = await db_session.execute(
        select(Payment).where(Payment.id == payment_id)
    )
    assert payment_result.scalar_one().status == PaymentStatus.PENDING

    ledger_count = await db_session.execute(
        select(func.count()).select_from(LedgerTransaction)
    )
    assert ledger_count.scalar_one() == 0


@pytest.mark.anyio
async def test_wallet_balance_uses_posted_ledger_entries(db_session):
    customer = await create_active_customer(db_session)
    wallet = await LedgerService.create_customer_wallet(
        db_session,
        customer,
        "EUR",
    )

    wallet_account_result = await db_session.execute(
        select(LedgerAccount).where(LedgerAccount.wallet_id == wallet.id)
    )
    wallet_account = wallet_account_result.scalar_one()
    clearing_account = LedgerAccount(
        account_code=f"TEST:CLEARING:{uuid.uuid4().hex}",
        account_type=AccountType.PAYMENT_CLEARING,
        currency="EUR",
        is_active=True,
    )
    db_session.add(clearing_account)
    await db_session.commit()

    await LedgerService.post_transaction(
        db_session,
        f"TEST:BALANCE:{uuid.uuid4().hex}",
        [
            {
                "account_id": clearing_account.id,
                "direction": "debit",
                "amount": "18.75",
                "currency": "EUR",
            },
            {
                "account_id": wallet_account.id,
                "direction": "credit",
                "amount": "18.75",
                "currency": "EUR",
            },
        ],
    )

    balance = await LedgerService.get_wallet_balance(
        db_session,
        customer.id,
        wallet.id,
    )

    assert balance["balance"] == Decimal("18.75000000")
    assert balance["currency"] == "EUR"
    assert balance["status"] == "active"
