from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin_models import AdminAuditEvent, AdminUser
from app.api.admin import CurrentAdmin, require_role
from app.database import get_db
from app.merchant_models import Merchant, MerchantCheckout, MerchantRefund

router = APIRouter(prefix="/admin/merchant-refunds", tags=["Merchant Refund Governance"])
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]
REFUND_REVIEW_ROLES = {"super_admin", "finance_admin"}


class RefundReviewDecision(BaseModel):
    decision: Literal["approve", "reject"]
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("A meaningful review reason of at least five characters is required.")
        return cleaned


class RefundAuthorization(BaseModel):
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("A meaningful authorization reason of at least five characters is required.")
        return cleaned


async def write_refund_audit(
    db: AsyncSession,
    admin: AdminUser,
    action: str,
    refund: MerchantRefund,
    details: dict,
) -> None:
    import json

    db.add(
        AdminAuditEvent(
            admin_user_id=admin.id,
            action=action,
            target_type="merchant_refund",
            target_id=str(refund.id),
            details=json.dumps(details, sort_keys=True),
        )
    )


@router.get("")
async def list_refunds(
    admin: CurrentAdmin,
    db: DatabaseSession,
    status_filter: str | None = Query(default=None, max_length=20),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
):
    require_role(admin, REFUND_REVIEW_ROLES)
    query = (
        select(MerchantRefund, Merchant, MerchantCheckout)
        .join(Merchant, Merchant.id == MerchantRefund.merchant_id)
        .join(MerchantCheckout, MerchantCheckout.id == MerchantRefund.checkout_id)
        .order_by(MerchantRefund.created_at.asc(), MerchantRefund.id.asc())
        .limit(limit)
        .offset(offset)
    )
    if status_filter is not None:
        allowed = {"requested", "approved", "authorized", "rejected", "processing", "succeeded", "failed"}
        if status_filter not in allowed:
            raise HTTPException(status_code=400, detail="Invalid refund status filter.")
        query = query.where(MerchantRefund.status == status_filter)
    rows = (await db.execute(query)).all()
    return [
        {
            "refund_id": str(refund.id),
            "refund_ref": refund.refund_ref,
            "merchant_id": str(merchant.id),
            "merchant_name": merchant.display_name,
            "checkout_id": str(checkout.id),
            "checkout_reference": checkout.tx_ref,
            "amount": str(refund.amount),
            "currency": refund.currency,
            "reason": refund.reason,
            "status": refund.status,
            "reviewed_by_admin_id": str(refund.reviewed_by_admin_id) if refund.reviewed_by_admin_id else None,
            "reviewed_at": refund.reviewed_at.isoformat() if refund.reviewed_at else None,
            "review_reason": refund.review_reason,
            "authorized_by_admin_id": str(refund.authorized_by_admin_id) if refund.authorized_by_admin_id else None,
            "authorized_at": refund.authorized_at.isoformat() if refund.authorized_at else None,
            "created_at": refund.created_at.isoformat(),
        }
        for refund, merchant, checkout in rows
    ]


@router.post("/{refund_id}/review")
async def review_refund(
    refund_id: UUID,
    data: RefundReviewDecision,
    admin: CurrentAdmin,
    db: DatabaseSession,
):
    require_role(admin, REFUND_REVIEW_ROLES)
    refund = await db.get(MerchantRefund, refund_id, with_for_update=True)
    if refund is None:
        raise HTTPException(status_code=404, detail="Merchant refund not found.")
    if refund.status != "requested":
        raise HTTPException(status_code=409, detail="Only requested refunds can be reviewed.")

    refund.reviewed_by_admin_id = admin.id
    refund.reviewed_at = datetime.now(UTC)
    refund.review_reason = data.reason.strip()
    refund.status = "approved" if data.decision == "approve" else "rejected"
    await write_refund_audit(
        db,
        admin,
        "merchant_refund.reviewed",
        refund,
        {"decision": data.decision, "reason": refund.review_reason},
    )
    await db.commit()
    return {
        "refund_id": str(refund.id),
        "refund_ref": refund.refund_ref,
        "status": refund.status,
        "reviewed_at": refund.reviewed_at.isoformat(),
    }


@router.post("/{refund_id}/authorize")
async def authorize_refund(
    refund_id: UUID,
    data: RefundAuthorization,
    admin: CurrentAdmin,
    db: DatabaseSession,
):
    require_role(admin, REFUND_REVIEW_ROLES)
    refund = await db.get(MerchantRefund, refund_id, with_for_update=True)
    if refund is None:
        raise HTTPException(status_code=404, detail="Merchant refund not found.")
    if refund.status != "approved":
        raise HTTPException(status_code=409, detail="Only approved refunds can be authorized.")
    if refund.reviewed_by_admin_id == admin.id:
        raise HTTPException(
            status_code=403,
            detail="The reviewing administrator cannot authorize the same refund.",
        )

    refund.authorized_by_admin_id = admin.id
    refund.authorized_at = datetime.now(UTC)
    refund.status = "authorized"
    await write_refund_audit(
        db,
        admin,
        "merchant_refund.authorized",
        refund,
        {"reason": data.reason.strip(), "reviewed_by_admin_id": str(refund.reviewed_by_admin_id)},
    )
    await db.commit()
    return {
        "refund_id": str(refund.id),
        "refund_ref": refund.refund_ref,
        "status": refund.status,
        "authorized_at": refund.authorized_at.isoformat(),
        "provider_execution": "not_started",
        "ledger_mutation": "none",
    }
