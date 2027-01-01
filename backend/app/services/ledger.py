from collections import defaultdict
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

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


class LedgerService:

    @staticmethod
    async def create_customer_wallet(
        db: AsyncSession,
        customer: Customer,
        currency: str,
    ):

        currency = currency.upper()

        if len(currency) != 3 or not currency.isalpha():
            raise HTTPException(
                status_code=400,
                detail="Invalid currency",
            )

        # Authentication may already have opened an implicit read transaction
        # on this request's session. Finish it before starting the wallet
        # creation transaction; otherwise AsyncSession.begin() raises.
        if db.in_transaction():
            await db.commit()

        async with db.begin():

            customer_result = await db.execute(
                select(Customer)
                .where(Customer.id == customer.id)
                .with_for_update()
            )

            locked_customer = customer_result.scalar_one_or_none()

            if not locked_customer:
                raise HTTPException(
                    status_code=404,
                    detail="Customer not found",
                )

            if locked_customer.status.value != "active":
                raise HTTPException(
                    status_code=403,
                    detail="Customer account is not active",
                )

            existing = await db.execute(
                select(Wallet).where(
                    Wallet.customer_id == customer.id,
                    Wallet.currency == currency,
                )
            )

            if existing.scalar_one_or_none():
                raise HTTPException(
                    status_code=409,
                    detail="Wallet already exists",
                )

            wallet = Wallet(
                customer_id=customer.id,
                currency=currency,
                status=WalletStatus.ACTIVE,
            )

            db.add(wallet)

            await db.flush()

            account = LedgerAccount(
                account_code=f"WALLET:{wallet.id}",
                account_type=AccountType.CUSTOMER_WALLET,
                customer_id=customer.id,
                wallet_id=wallet.id,
                currency=currency,
                is_active=True,
            )

            db.add(account)

            await db.flush()

        return wallet

    @staticmethod
    async def post_transaction(
        db: AsyncSession,
        reference: str,
        entries: list[dict],
        minimum_balances: dict[UUID, Decimal] | None = None,
    ):

        if not reference or len(reference) > 100:
            raise HTTPException(
                status_code=400,
                detail="Invalid ledger reference",
            )

        if len(entries) < 2:
            raise HTTPException(
                status_code=400,
                detail="A ledger transaction requires at least two entries",
            )

        totals = defaultdict(
            lambda: {
                "debit": Decimal(0),
                "credit": Decimal(0),
            }
        )

        account_ids = set()

        for entry in entries:

            account_id = entry["account_id"]
            amount = Decimal(str(entry["amount"]))
            direction = entry["direction"]
            currency = entry["currency"].upper()

            if amount <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="Ledger amounts must be positive",
                )

            if direction not in ("debit", "credit"):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid ledger direction",
                )

            if len(currency) != 3 or not currency.isalpha():
                raise HTTPException(
                    status_code=400,
                    detail="Invalid ledger currency",
                )

            account_ids.add(account_id)

            totals[currency][direction] += amount

        for currency, amounts in totals.items():

            if amounts["debit"] != amounts["credit"]:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Unbalanced ledger transaction for {currency}"
                    ),
                )

        # The authenticated route may have an implicit transaction from its
        # customer lookup. End it before this service starts its own atomic
        # ledger posting transaction.
        if db.in_transaction():
            await db.commit()

        async with db.begin():

            existing = await db.execute(
                select(LedgerTransaction)
                .where(LedgerTransaction.reference == reference)
                .with_for_update()
            )

            existing_transaction = existing.scalar_one_or_none()

            if existing_transaction:

                if existing_transaction.status == LedgerStatus.POSTED:
                    return existing_transaction

                raise HTTPException(
                    status_code=409,
                    detail="Ledger reference already exists",
                )

            locked_accounts = await db.execute(
                select(LedgerAccount)
                .where(LedgerAccount.id.in_(account_ids))
                .order_by(LedgerAccount.id)
                .with_for_update()
            )

            accounts = {
                account.id: account
                for account in locked_accounts.scalars().all()
            }

            if len(accounts) != len(account_ids):
                raise HTTPException(
                    status_code=404,
                    detail="One or more ledger accounts do not exist",
                )

            # Re-check the reference after acquiring account locks. Two
            # concurrent retries can both observe no transaction before the
            # lock; the second must reuse the first committed posting.
            raced_result = await db.execute(
                select(LedgerTransaction)
                .where(LedgerTransaction.reference == reference)
                .with_for_update()
            )
            raced_transaction = raced_result.scalar_one_or_none()
            if raced_transaction is not None:
                if raced_transaction.status == LedgerStatus.POSTED:
                    return raced_transaction
                raise HTTPException(
                    status_code=409,
                    detail="Ledger reference already exists",
                )

            for entry in entries:

                account = accounts[entry["account_id"]]

                if not account.is_active:
                    raise HTTPException(
                        status_code=403,
                        detail="Ledger account is inactive",
                    )

                if account.currency != entry["currency"].upper():
                    raise HTTPException(
                        status_code=400,
                        detail="Ledger currency does not match account currency",
                    )

            # Optional available-balance guard. Accounts are already locked in
            # deterministic order, so concurrent debits cannot both spend the
            # same wallet balance.
            for account_id, minimum_balance in (minimum_balances or {}).items():
                if account_id not in accounts:
                    raise HTTPException(status_code=400, detail="Balance guard references an unknown ledger account.")
                balance_expression = func.coalesce(
                    func.sum(
                        case(
                            (LedgerEntry.direction == EntryDirection.CREDIT, LedgerEntry.amount),
                            else_=-LedgerEntry.amount,
                        )
                    ),
                    Decimal(0),
                )
                balance_result = await db.execute(
                    select(balance_expression)
                    .select_from(LedgerEntry)
                    .join(LedgerTransaction, LedgerTransaction.id == LedgerEntry.ledger_transaction_id)
                    .where(
                        LedgerEntry.ledger_account_id == account_id,
                        LedgerTransaction.status == LedgerStatus.POSTED,
                    )
                )
                current_balance = balance_result.scalar_one()
                if current_balance < Decimal(str(minimum_balance)):
                    raise HTTPException(status_code=409, detail="Insufficient available wallet balance.")

            transaction = LedgerTransaction(
                reference=reference,
                status=LedgerStatus.PENDING,
            )

            db.add(transaction)

            await db.flush()

            for entry in entries:

                ledger_entry = LedgerEntry(
                    ledger_transaction_id=transaction.id,
                    ledger_account_id=entry["account_id"],
                    direction=EntryDirection(entry["direction"]),
                    amount=Decimal(str(entry["amount"])),
                    currency=entry["currency"].upper(),
                )

                db.add(ledger_entry)

            transaction.status = LedgerStatus.POSTED

            await db.flush()

        return transaction

    @staticmethod
    async def get_wallet_balance(
        db: AsyncSession,
        customer_id: UUID,
        wallet_id: UUID,
    ):

        wallet_result = await db.execute(
            select(Wallet).where(
                Wallet.id == wallet_id,
                Wallet.customer_id == customer_id,
            )
        )

        wallet = wallet_result.scalar_one_or_none()

        if not wallet:
            raise HTTPException(
                status_code=404,
                detail="Wallet not found",
            )

        account_result = await db.execute(
            select(LedgerAccount).where(
                LedgerAccount.wallet_id == wallet.id
            )
        )

        account = account_result.scalar_one_or_none()

        if not account:
            raise HTTPException(
                status_code=404,
                detail="Ledger account not found",
            )

        balance_expression = func.coalesce(
            func.sum(
                case(
                    (
                        LedgerEntry.direction == EntryDirection.CREDIT,
                        LedgerEntry.amount,
                    ),
                    else_=-LedgerEntry.amount,
                )
            ),
            Decimal(0),
        )

        balance_result = await db.execute(
            select(balance_expression)
            .select_from(LedgerEntry)
            .join(
                LedgerTransaction,
                LedgerTransaction.id == LedgerEntry.ledger_transaction_id,
            )
            .where(
                LedgerEntry.ledger_account_id == account.id,
                LedgerTransaction.status == LedgerStatus.POSTED,
            )
        )

        balance = balance_result.scalar_one()

        return {
            "wallet_id": str(wallet.id),
            "currency": wallet.currency,
            "balance": balance,
            "status": wallet.status.value,
        }
