from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_customer
from app.beneficiary_models import Beneficiary
from app.beneficiary_schemas import BeneficiaryCreate, BeneficiaryResponse
from app.compliance_models import AMLStatus, KYCRecord, KYCStatus
from app.database import get_db
from app.models import Customer, CustomerStatus

router = APIRouter(prefix="/beneficiaries", tags=["Beneficiaries"])
CurrentCustomer = Annotated[Customer, Depends(get_current_customer)]
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]


async def require_transfer_eligibility(db: AsyncSession, customer: Customer) -> None:
    if customer.status != CustomerStatus.ACTIVE or not customer.email_verified:
        raise HTTPException(status_code=403, detail="Account is not eligible for remittance services.")
    result = await db.execute(select(KYCRecord).where(KYCRecord.customer_id == customer.id))
    record = result.scalar_one_or_none()
    if not record or record.status != KYCStatus.APPROVED or record.aml_status != AMLStatus.CLEAR:
        raise HTTPException(status_code=403, detail="Approved KYC and clear AML review are required.")


@router.post("/", response_model=BeneficiaryResponse, status_code=status.HTTP_201_CREATED)
async def create_beneficiary(
    data: BeneficiaryCreate,
    customer: CurrentCustomer,
    db: DatabaseSession,
):
    await require_transfer_eligibility(db, customer)
    existing = await db.execute(
        select(Beneficiary).where(
            Beneficiary.customer_id == customer.id,
            Beneficiary.provider == data.provider,
            Beneficiary.provider_beneficiary_id == data.provider_beneficiary_id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Beneficiary already exists.")

    beneficiary = Beneficiary(
        customer_id=customer.id,
        full_name=data.full_name,
        country=data.country,
        currency=data.currency,
        payout_method=data.payout_method,
        provider=data.provider,
        provider_beneficiary_id=data.provider_beneficiary_id,
        account_last4=data.account_last4,
        is_verified=False,
        is_active=True,
    )
    db.add(beneficiary)
    try:
        await db.commit()
        await db.refresh(beneficiary)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Beneficiary already exists.") from exc
    return beneficiary


@router.get("/", response_model=list[BeneficiaryResponse])
async def list_beneficiaries(customer: CurrentCustomer, db: DatabaseSession):
    result = await db.execute(
        select(Beneficiary)
        .where(Beneficiary.customer_id == customer.id, Beneficiary.is_active.is_(True))
        .order_by(Beneficiary.created_at.desc())
        .limit(100)
    )
    return result.scalars().all()


@router.delete("/{beneficiary_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_beneficiary(
    beneficiary_id: UUID,
    customer: CurrentCustomer,
    db: DatabaseSession,
):
    result = await db.execute(
        select(Beneficiary).where(
            Beneficiary.id == beneficiary_id,
            Beneficiary.customer_id == customer.id,
        )
    )
    beneficiary = result.scalar_one_or_none()
    if beneficiary is None:
        raise HTTPException(status_code=404, detail="Beneficiary not found.")
    beneficiary.is_active = False
    await db.commit()
    return None
