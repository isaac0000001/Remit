from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.merchant_dependencies import MerchantApiPrincipal, require_merchant_scope
from app.database import get_db
from app.models import (
    AccountType,
    EntryDirection,
    LedgerAccount,
    LedgerEntry,
    LedgerStatus,
    LedgerTransaction,
)

router = APIRouter(prefix="/merchant/v1", tags=["Merchant Balance"])
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]
LiveBalancePrincipal = Annotated[
    MerchantApiPrincipal,
    Depends(require_merchant_scope("balance:read", expected_environment="live")),
]


class MerchantCurrencyBalance(BaseModel):
    currency: str
    ledger_balance: Decimal


class MerchantSettlementItem(BaseModel):
    reference: str
    currency: str
    amount: Decimal
    created_at: datetime


@router.get("/balance", response_model=list[MerchantCurrencyBalance])
async def get_merchant_balances(
    principal: LiveBalancePrincipal,
    db: DatabaseSession,
):
    """Return posted ledger balances for the authenticated merchant only."""
    balance_expression = func.sum(
        case(
            (LedgerEntry.direction == EntryDirection.CREDIT, LedgerEntry.amount),
            else_=-LedgerEntry.amount,
        )
    )
    result = await db.execute(
        select(LedgerAccount.currency, balance_expression.label("ledger_balance"))
        .join(LedgerEntry, LedgerEntry.ledger_account_id == LedgerAccount.id)
        .join(LedgerTransaction, LedgerTransaction.id == LedgerEntry.ledger_transaction_id)
        .where(
            LedgerAccount.merchant_id == principal.merchant_id,
            LedgerAccount.account_type == AccountType.MERCHANT_BALANCE,
            LedgerAccount.is_active.is_(True),
            LedgerTransaction.status == LedgerStatus.POSTED,
        )
        .group_by(LedgerAccount.currency)
        .order_by(LedgerAccount.currency)
    )
    return [
        MerchantCurrencyBalance(currency=currency, ledger_balance=amount or Decimal(0))
        for currency, amount in result.all()
    ]


@router.get("/settlements", response_model=list[MerchantSettlementItem])
async def list_merchant_settlements(
    principal: LiveBalancePrincipal,
    db: DatabaseSession,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000),
):
    """List posted merchant collection credits, never other merchants' ledger rows."""
    result = await db.execute(
        select(
            LedgerTransaction.reference,
            LedgerEntry.currency,
            LedgerEntry.amount,
            LedgerTransaction.created_at,
        )
        .join(LedgerEntry, LedgerEntry.ledger_transaction_id == LedgerTransaction.id)
        .join(LedgerAccount, LedgerAccount.id == LedgerEntry.ledger_account_id)
        .where(
            LedgerAccount.merchant_id == principal.merchant_id,
            LedgerAccount.account_type == AccountType.MERCHANT_BALANCE,
            LedgerEntry.direction == EntryDirection.CREDIT,
            LedgerTransaction.status == LedgerStatus.POSTED,
            LedgerTransaction.reference.like("MERCHANT_CHECKOUT:%"),
        )
        .order_by(LedgerTransaction.created_at.desc(), LedgerTransaction.reference.desc())
        .limit(limit)
        .offset(offset)
    )
    return [
        MerchantSettlementItem(
            reference=reference,
            currency=currency,
            amount=amount,
            created_at=created_at,
        )
        for reference, currency, amount, created_at in result.all()
    ]
