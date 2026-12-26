from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_customer
from app.database import get_db
from app.models import Customer, RemittanceTransfer
from app.transfer_schemas import TransferResponse

router = APIRouter(prefix="/transfers", tags=["Transfers"])
CurrentCustomer = Annotated[Customer, Depends(get_current_customer)]
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=list[TransferResponse])
async def list_transfers(
    customer: CurrentCustomer,
    db: DatabaseSession,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    result = await db.execute(
        select(RemittanceTransfer)
        .where(RemittanceTransfer.customer_id == customer.id)
        .order_by(RemittanceTransfer.created_at.desc(), RemittanceTransfer.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return result.scalars().all()


@router.get("/{transfer_id}", response_model=TransferResponse)
async def get_transfer(
    transfer_id: UUID,
    customer: CurrentCustomer,
    db: DatabaseSession,
):
    result = await db.execute(
        select(RemittanceTransfer).where(
            RemittanceTransfer.id == transfer_id,
            RemittanceTransfer.customer_id == customer.id,
        )
    )
    transfer = result.scalar_one_or_none()
    if transfer is None:
        raise HTTPException(status_code=404, detail="Transfer not found.")
    return transfer
