from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_customer
from app.database import get_db
from app.internal_transfer_models import InternalWalletTransfer
from app.internal_transfer_schemas import (
    InternalWalletTransferCreate,
    InternalWalletTransferResponse,
)
from app.models import Customer
from app.services.internal_transfers import create_internal_transfer, remit_id_for


def serialize_transfer(transfer: InternalWalletTransfer) -> dict:
    return {
        "id": transfer.id,
        "sender_remit_id": remit_id_for(transfer.sender_customer_id),
        "recipient_remit_id": remit_id_for(transfer.recipient_customer_id),
        "amount": transfer.amount,
        "currency": transfer.currency,
        "status": transfer.status,
        "created_at": transfer.created_at,
        "completed_at": transfer.completed_at,
    }


router = APIRouter(prefix="/wallet-transfers", tags=["Internal Wallet Transfers"])
CurrentCustomer = Annotated[Customer, Depends(get_current_customer)]
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/identity")
async def get_remit_identity(customer: CurrentCustomer):
    return {"remit_id": remit_id_for(customer.id)}


@router.post(
    "/",
    response_model=InternalWalletTransferResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_wallet_transfer(
    data: InternalWalletTransferCreate,
    customer: CurrentCustomer,
    db: DatabaseSession,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=100)],
):
    transfer = await create_internal_transfer(
        db,
        customer,
        recipient_remit_id=data.recipient_remit_id,
        sender_wallet_id=data.sender_wallet_id,
        amount=data.amount,
        idempotency_key=idempotency_key,
    )
    return serialize_transfer(transfer)


@router.get("/", response_model=list[InternalWalletTransferResponse])
async def list_wallet_transfers(
    customer: CurrentCustomer,
    db: DatabaseSession,
    limit: int = 25,
):
    if not 1 <= limit <= 100:
        raise HTTPException(status_code=400, detail="Limit must be between 1 and 100.")
    result = await db.execute(
        select(InternalWalletTransfer)
        .where(
            or_(
                InternalWalletTransfer.sender_customer_id == customer.id,
                InternalWalletTransfer.recipient_customer_id == customer.id,
            )
        )
        .order_by(InternalWalletTransfer.created_at.desc(), InternalWalletTransfer.id.desc())
        .limit(limit)
    )
    return [serialize_transfer(transfer) for transfer in result.scalars().all()]
