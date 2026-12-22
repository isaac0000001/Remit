import json
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from jwt.exceptions import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.compliance_models import AMLStatus, KYCRecord, KYCStatus
from app.database import get_db
from app.admin_models import AdminAuditEvent, AdminUser
from app.models import Customer, CustomerStatus
from app.config import settings
from app.security import create_access_token, decode_access_token, verify_password

router = APIRouter(prefix="/admin", tags=["Administration"])
bearer = HTTPBearer(auto_error=False)
Db = Annotated[AsyncSession, Depends(get_db)]


class AdminLogin(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class AdminToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class KYCReview(BaseModel):
    status: KYCStatus
    aml_status: AMLStatus
    review_notes: str | None = Field(default=None, max_length=2000)


class CustomerStatusChange(BaseModel):
    status: CustomerStatus
    reason: str = Field(min_length=5, max_length=500)


async def get_current_admin(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Db,
) -> AdminUser:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Administrator authentication required.")
    try:
        payload = decode_access_token(credentials.credentials, expected_type="admin_access")
        admin_id = UUID(payload["sub"])
    except (InvalidTokenError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=401, detail="Invalid administrator token.") from exc
    admin = await db.get(AdminUser, admin_id)
    if admin is None or not admin.is_active:
        raise HTTPException(status_code=403, detail="Administrator access is disabled.")
    return admin


CurrentAdmin = Annotated[AdminUser, Depends(get_current_admin)]


def require_role(admin: AdminUser, allowed: set[str]) -> None:
    if admin.role not in allowed:
        raise HTTPException(status_code=403, detail="Insufficient administrator permissions.")


async def audit(
    db: AsyncSession,
    admin: AdminUser,
    action: str,
    target_type: str,
    target_id: str,
    details: dict,
) -> None:
    db.add(AdminAuditEvent(
        admin_user_id=admin.id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=json.dumps(details, sort_keys=True),
    ))


@router.post("/login", response_model=AdminToken)
async def admin_login(data: AdminLogin, db: Db):
    email = data.email.strip().lower()
    result = await db.execute(select(AdminUser).where(AdminUser.email == email))
    admin = result.scalar_one_or_none()
    if admin is None or not admin.is_active or not verify_password(data.password, admin.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = create_access_token(admin.id.hex, token_type="admin_access")
    return AdminToken(access_token=token, expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)


@router.get("/me")
async def admin_profile(admin: CurrentAdmin):
    return {"id": str(admin.id), "email": admin.email, "role": admin.role}


@router.get("/kyc")
async def list_kyc(
    admin: CurrentAdmin,
    db: Db,
    status_filter: KYCStatus | None = None,
    limit: int = 50,
    offset: int = 0,
):
    require_role(admin, {"super_admin", "compliance_admin"})
    if not 1 <= limit <= 100 or offset < 0:
        raise HTTPException(status_code=400, detail="Invalid pagination.")
    query = select(KYCRecord).order_by(KYCRecord.created_at.desc()).limit(limit).offset(offset)
    if status_filter is not None:
        query = query.where(KYCRecord.status == status_filter)
    records = (await db.execute(query)).scalars().all()
    return [{
        "id": str(item.id),
        "customer_id": str(item.customer_id),
        "date_of_birth": item.date_of_birth.isoformat(),
        "nationality": item.nationality,
        "residential_country": item.residential_country,
        "document_type": item.document_type.value,
        "status": item.status.value,
        "aml_status": item.aml_status.value,
        "created_at": item.created_at.isoformat(),
    } for item in records]


@router.patch("/kyc/{record_id}")
async def review_kyc(
    record_id: UUID,
    data: KYCReview,
    admin: CurrentAdmin,
    db: Db,
):
    require_role(admin, {"super_admin", "compliance_admin"})
    if data.status == KYCStatus.APPROVED and data.aml_status != AMLStatus.CLEAR:
        raise HTTPException(status_code=422, detail="KYC cannot be approved until AML status is clear.")
    record = await db.get(KYCRecord, record_id, with_for_update=True)
    if record is None:
        raise HTTPException(status_code=404, detail="KYC record not found.")
    record.status = data.status
    record.aml_status = data.aml_status
    record.review_notes = data.review_notes
    record.reviewed_at = datetime.now(UTC)
    await audit(db, admin, "kyc.reviewed", "kyc_record", str(record.id), {
        "status": data.status.value,
        "aml_status": data.aml_status.value,
    })
    await db.commit()
    return {"id": str(record.id), "status": record.status.value, "aml_status": record.aml_status.value}


@router.patch("/customers/{customer_id}/status")
async def change_customer_status(
    customer_id: UUID,
    data: CustomerStatusChange,
    admin: CurrentAdmin,
    db: Db,
):
    require_role(admin, {"super_admin", "compliance_admin"})
    customer = await db.get(Customer, customer_id, with_for_update=True)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found.")
    if data.status == CustomerStatus.ACTIVE:
        result = await db.execute(select(KYCRecord).where(KYCRecord.customer_id == customer.id))
        kyc = result.scalar_one_or_none()
        if kyc is None or kyc.status != KYCStatus.APPROVED or kyc.aml_status != AMLStatus.CLEAR:
            raise HTTPException(status_code=422, detail="Customer requires approved KYC and clear AML review.")
        if not customer.email_verified:
            raise HTTPException(status_code=422, detail="Customer email must be verified before activation.")
    previous = customer.status.value
    customer.status = data.status
    await audit(db, admin, "customer.status_changed", "customer", str(customer.id), {
        "from": previous, "to": data.status.value, "reason": data.reason,
    })
    await db.commit()
    return {"customer_id": str(customer.id), "status": customer.status.value}
