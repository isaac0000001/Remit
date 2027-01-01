from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_customer
from app.database import get_db
from app.merchant_models import Merchant, MerchantApiKey
from app.models import Customer
from app.services.merchant_onboarding import (
    ALLOWED_MERCHANT_SCOPES,
    create_merchant,
    issue_api_key,
    revoke_api_key,
)

router = APIRouter(prefix="/merchants", tags=["Merchants"])

CurrentCustomer = Annotated[Customer, Depends(get_current_customer)]
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]


class MerchantCreate(BaseModel):
    legal_name: str = Field(min_length=1, max_length=200)
    display_name: str = Field(min_length=1, max_length=120)
    country: str = Field(min_length=2, max_length=2)


class MerchantResponse(BaseModel):
    id: UUID
    legal_name: str
    display_name: str
    country: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ApiKeyCreate(BaseModel):
    environment: str = Field(pattern="^(test|live)$")
    scopes: list[str] = Field(min_length=1, max_length=len(ALLOWED_MERCHANT_SCOPES))
    expires_in_days: int | None = Field(default=90, ge=1, le=365)


class ApiKeyIssuedResponse(BaseModel):
    key_id: str
    environment: str
    scopes: list[str]
    expires_at: datetime | None
    secret: str
    warning: str = "Copy this secret now. It will not be shown again."


class ApiKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key_id: str
    environment: str
    scopes: list[str]
    created_at: datetime
    expires_at: datetime | None
    revoked_at: datetime | None
    last_used_at: datetime | None


@router.post("", response_model=MerchantResponse, status_code=status.HTTP_201_CREATED)
async def register_merchant(
    data: MerchantCreate,
    customer: CurrentCustomer,
    db: DatabaseSession,
):
    merchant = await create_merchant(
        db,
        customer,
        legal_name=data.legal_name,
        display_name=data.display_name,
        country=data.country,
    )
    await db.commit()
    await db.refresh(merchant)
    return merchant


@router.get("", response_model=list[MerchantResponse])
async def list_my_merchants(customer: CurrentCustomer, db: DatabaseSession):
    result = await db.execute(
        select(Merchant)
        .where(Merchant.owner_customer_id == customer.id)
        .order_by(Merchant.created_at.desc())
    )
    return result.scalars().all()


@router.post(
    "/{merchant_id}/api-keys",
    response_model=ApiKeyIssuedResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_merchant_api_key(
    merchant_id: UUID,
    data: ApiKeyCreate,
    customer: CurrentCustomer,
    db: DatabaseSession,
):
    if any(scope not in ALLOWED_MERCHANT_SCOPES for scope in data.scopes):
        raise HTTPException(status_code=400, detail="One or more API scopes are not permitted.")
    key, issued = await issue_api_key(
        db,
        customer.id,
        merchant_id,
        environment=data.environment,
        scopes=data.scopes,
        expires_in_days=data.expires_in_days,
    )
    await db.commit()
    await db.refresh(key)
    return ApiKeyIssuedResponse(
        key_id=key.key_id,
        environment=key.environment,
        scopes=key.scopes,
        expires_at=key.expires_at,
        secret=issued.secret,
    )


@router.get("/{merchant_id}/api-keys", response_model=list[ApiKeyResponse])
async def list_merchant_api_keys(
    merchant_id: UUID,
    customer: CurrentCustomer,
    db: DatabaseSession,
):
    owned = await db.execute(
        select(Merchant.id).where(
            Merchant.id == merchant_id,
            Merchant.owner_customer_id == customer.id,
        )
    )
    if owned.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Merchant resource not found.")
    result = await db.execute(
        select(MerchantApiKey)
        .where(MerchantApiKey.merchant_id == merchant_id)
        .order_by(MerchantApiKey.created_at.desc())
    )
    return result.scalars().all()


@router.delete("/{merchant_id}/api-keys/{key_id}", response_model=ApiKeyResponse)
async def revoke_merchant_api_key(
    merchant_id: UUID,
    key_id: str,
    customer: CurrentCustomer,
    db: DatabaseSession,
):
    key = await revoke_api_key(db, customer.id, merchant_id, key_id)
    await db.commit()
    await db.refresh(key)
    return key
