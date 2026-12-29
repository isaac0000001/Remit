import json
import secrets
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin_models import AdminUser
from app.api.admin import CurrentAdmin, require_role
from app.compliance_models import KYCRecord
from app.crm_models import (
    SupportCase,
    SupportCaseEvent,
    SupportCaseNote,
    SupportCasePriority,
    SupportCaseStatus,
)
from app.database import get_db
from app.models import Customer, RemittanceTransfer

router = APIRouter(prefix="/admin/crm", tags=["Admin CRM"])
Db = Annotated[AsyncSession, Depends(get_db)]
CASE_MANAGERS = {"super_admin", "operations_manager", "support_lead"}
CASE_AGENTS = CASE_MANAGERS | {"support_agent"}


class CaseCreate(BaseModel):
    customer_id: UUID
    transfer_id: UUID | None = None
    category: str = Field(min_length=2, max_length=50)
    subject: str = Field(min_length=3, max_length=180)
    description: str = Field(min_length=5, max_length=5000)
    priority: SupportCasePriority = SupportCasePriority.NORMAL


class CaseUpdate(BaseModel):
    status: SupportCaseStatus | None = None
    priority: SupportCasePriority | None = None
    assigned_admin_id: UUID | None = None
    resolution_code: str | None = Field(default=None, max_length=60)


class NoteCreate(BaseModel):
    visibility: str = Field(pattern="^(internal|customer)$")
    body: str = Field(min_length=1, max_length=5000)


def require_support(admin: AdminUser, managers_only: bool = False) -> None:
    allowed = CASE_MANAGERS if managers_only else CASE_AGENTS
    require_role(admin, allowed)


def require_case_access(admin: AdminUser, case: SupportCase) -> None:
    if admin.role not in CASE_MANAGERS and case.assigned_admin_id != admin.id:
        raise HTTPException(status_code=404, detail="Case not found.")


def case_payload(case: SupportCase) -> dict:
    return {
        "id": str(case.id), "reference": case.reference,
        "customer_id": str(case.customer_id),
        "transfer_id": str(case.transfer_id) if case.transfer_id else None,
        "category": case.category, "subject": case.subject,
        "description": case.description, "status": case.status.value,
        "priority": case.priority.value, "channel": case.channel,
        "assigned_admin_id": str(case.assigned_admin_id) if case.assigned_admin_id else None,
        "resolution_code": case.resolution_code,
        "created_at": case.created_at.isoformat(), "updated_at": case.updated_at.isoformat(),
        "resolved_at": case.resolved_at.isoformat() if case.resolved_at else None,
    }


@router.get("/customers")
async def customer_directory(
    admin: CurrentAdmin, db: Db,
    search: str | None = Query(default=None, min_length=2, max_length=120),
    country: str | None = Query(default=None, min_length=2, max_length=2, pattern="^[A-Za-z]{2}$"),
    status: str | None = Query(default=None, max_length=20),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    require_support(admin)
    if admin.role not in CASE_MANAGERS and not search:
        raise HTTPException(status_code=400, detail="Support agents must search for a customer by name or email.")
    query = select(Customer).order_by(Customer.created_at.desc(), Customer.id.desc())
    if search:
        term = f"%{search.strip().lower()}%"
        query = query.where((Customer.email.ilike(term)) | (Customer.first_name.ilike(term)) | (Customer.last_name.ilike(term)))
    if country:
        query = query.where(Customer.country == country.upper())
    if status:
        query = query.where(Customer.status == status)
    effective_limit = min(limit, 10) if admin.role not in CASE_MANAGERS else limit
    customers = (await db.execute(query.limit(effective_limit).offset(offset))).scalars().all()
    if admin.role not in CASE_MANAGERS:
        return [{
            "id": str(c.id), "first_name": c.first_name,
            "last_name": c.last_name, "email": c.email, "country": c.country,
        } for c in customers]
    return [{
        "id": str(c.id), "first_name": c.first_name, "last_name": c.last_name,
        "email": c.email, "phone_last4": c.phone_number[-4:] if c.phone_number else None,
        "country": c.country, "status": c.status.value, "email_verified": c.email_verified,
        "created_at": c.created_at.isoformat(),
    } for c in customers]


@router.get("/customers/{customer_id}/360")
async def customer_360(customer_id: UUID, admin: CurrentAdmin, db: Db):
    require_support(admin)
    customer = await db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found.")
    if admin.role not in CASE_MANAGERS:
        assigned_case = (await db.execute(select(SupportCase.id).where(SupportCase.customer_id == customer.id, SupportCase.assigned_admin_id == admin.id).limit(1))).scalar_one_or_none()
        if assigned_case is None:
            raise HTTPException(status_code=404, detail="Customer profile not found.")
    case_query = select(SupportCase).where(SupportCase.customer_id == customer.id).order_by(SupportCase.created_at.desc()).limit(50)
    if admin.role not in CASE_MANAGERS:
        case_query = case_query.where(SupportCase.assigned_admin_id == admin.id)
    cases = (await db.execute(case_query)).scalars().all()
    transfer_query = select(RemittanceTransfer).where(RemittanceTransfer.customer_id == customer.id).order_by(RemittanceTransfer.created_at.desc()).limit(50)
    if admin.role not in CASE_MANAGERS:
        assigned_transfer_ids = [case.transfer_id for case in cases if case.transfer_id is not None]
        transfer_query = transfer_query.where(RemittanceTransfer.id.in_(assigned_transfer_ids)) if assigned_transfer_ids else transfer_query.where(RemittanceTransfer.id.is_(None))
    transfers = (await db.execute(transfer_query)).scalars().all()
    kyc = (await db.execute(select(KYCRecord).where(KYCRecord.customer_id == customer.id))).scalar_one_or_none() if admin.role == "super_admin" else None
    return {
        "customer": {"id": str(customer.id), "first_name": customer.first_name, "last_name": customer.last_name,
            "email": customer.email, "phone_last4": customer.phone_number[-4:] if customer.phone_number else None,
            "country": customer.country, "status": customer.status.value, "email_verified": customer.email_verified,
            "created_at": customer.created_at.isoformat()},
        "cases": [case_payload(c) for c in cases],
        "transfers": [{"id": str(t.id), "source_amount": str(t.source_amount), "source_currency": t.source_currency,
            "destination_amount": str(t.destination_amount), "destination_currency": t.destination_currency,
            "status": t.status.value, "created_at": t.created_at.isoformat()} for t in transfers],
        "compliance": ({"kyc_status": kyc.status.value, "aml_status": kyc.aml_status.value} if kyc else None),
    }


@router.get("/cases")
async def list_cases(
    admin: CurrentAdmin, db: Db,
    status: SupportCaseStatus | None = None,
    priority: SupportCasePriority | None = None,
    assigned_to_me: bool = False,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    require_support(admin)
    query = select(SupportCase).order_by(SupportCase.updated_at.desc()).limit(limit).offset(offset)
    if status is not None:
        query = query.where(SupportCase.status == status)
    if priority is not None:
        query = query.where(SupportCase.priority == priority)
    if admin.role not in CASE_MANAGERS or assigned_to_me:
        query = query.where(SupportCase.assigned_admin_id == admin.id)
    return [case_payload(c) for c in (await db.execute(query)).scalars().all()]


@router.post("/cases", status_code=201)
async def create_case(data: CaseCreate, admin: CurrentAdmin, db: Db):
    require_support(admin)
    customer = await db.get(Customer, data.customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found.")
    if data.transfer_id:
        transfer = await db.get(RemittanceTransfer, data.transfer_id)
        if transfer is None or transfer.customer_id != customer.id:
            raise HTTPException(status_code=422, detail="Transfer must belong to the selected customer.")
    case = SupportCase(
        reference=f"RMT-{secrets.token_hex(5).upper()}",
        customer_id=customer.id, transfer_id=data.transfer_id,
        category=data.category.strip().lower(), subject=data.subject.strip(),
        description=data.description.strip(), priority=data.priority,
        assigned_admin_id=admin.id if admin.role not in CASE_MANAGERS else None,
    )
    db.add(case)
    await db.flush()
    db.add(SupportCaseEvent(case_id=case.id, actor_admin_id=admin.id, event_type="case.created",
        details=json.dumps({"reference": case.reference, "priority": case.priority.value})))
    await db.commit()
    await db.refresh(case)
    return case_payload(case)


@router.get("/cases/{case_id}")
async def get_case(case_id: UUID, admin: CurrentAdmin, db: Db):
    require_support(admin)
    case = await db.get(SupportCase, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    require_case_access(admin, case)
    events = (await db.execute(select(SupportCaseEvent).where(SupportCaseEvent.case_id == case.id).order_by(SupportCaseEvent.created_at))).scalars().all()
    notes_query = select(SupportCaseNote).where(SupportCaseNote.case_id == case.id).order_by(SupportCaseNote.created_at)
    if admin.role not in CASE_MANAGERS:
        notes_query = notes_query.where(SupportCaseNote.visibility == "customer")
    notes = (await db.execute(notes_query)).scalars().all()
    return {**case_payload(case),
        "events": [{"event_type": e.event_type, "details": e.details, "created_at": e.created_at.isoformat()} for e in events],
        "notes": [{"visibility": n.visibility, "body": n.body, "created_at": n.created_at.isoformat()} for n in notes]}


@router.patch("/cases/{case_id}")
async def update_case(case_id: UUID, data: CaseUpdate, admin: CurrentAdmin, db: Db):
    require_support(admin)
    case = await db.get(SupportCase, case_id, with_for_update=True)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    require_case_access(admin, case)
    changes = data.model_dump(exclude_unset=True)
    if admin.role not in CASE_MANAGERS and set(changes) - {"status"}:
        raise HTTPException(status_code=403, detail="Support agents may only update case status.")
    if "assigned_admin_id" in changes:
        require_support(admin, managers_only=True)
        assignee_id = changes["assigned_admin_id"]
        if assignee_id is not None:
            assignee = await db.get(AdminUser, assignee_id)
            if assignee is None or not assignee.is_active or assignee.role not in CASE_AGENTS:
                raise HTTPException(status_code=422, detail="Assignee must be an active support administrator.")
    if "status" in changes and changes["status"] != case.status:
        allowed = {
            SupportCaseStatus.NEW: {SupportCaseStatus.TRIAGED, SupportCaseStatus.ASSIGNED, SupportCaseStatus.IN_PROGRESS},
            SupportCaseStatus.TRIAGED: {SupportCaseStatus.ASSIGNED, SupportCaseStatus.IN_PROGRESS, SupportCaseStatus.ESCALATED},
            SupportCaseStatus.ASSIGNED: {SupportCaseStatus.IN_PROGRESS, SupportCaseStatus.ESCALATED, SupportCaseStatus.WAITING_FOR_CUSTOMER, SupportCaseStatus.WAITING_FOR_PARTNER},
            SupportCaseStatus.IN_PROGRESS: {SupportCaseStatus.WAITING_FOR_CUSTOMER, SupportCaseStatus.WAITING_FOR_PARTNER, SupportCaseStatus.ESCALATED, SupportCaseStatus.RESOLVED},
            SupportCaseStatus.WAITING_FOR_CUSTOMER: {SupportCaseStatus.IN_PROGRESS, SupportCaseStatus.ESCALATED},
            SupportCaseStatus.WAITING_FOR_PARTNER: {SupportCaseStatus.IN_PROGRESS, SupportCaseStatus.ESCALATED},
            SupportCaseStatus.ESCALATED: {SupportCaseStatus.IN_PROGRESS, SupportCaseStatus.RESOLVED},
            SupportCaseStatus.RESOLVED: {SupportCaseStatus.CLOSED, SupportCaseStatus.IN_PROGRESS},
            SupportCaseStatus.CLOSED: {SupportCaseStatus.IN_PROGRESS},
        }
        if changes["status"] not in allowed[case.status]:
            raise HTTPException(status_code=422, detail="Invalid support-case status transition.")
    before = {k: (getattr(case, k).value if hasattr(getattr(case, k), "value") else str(getattr(case, k))) for k in changes}
    for key, value in changes.items():
        setattr(case, key, value)
    if changes.get("status") == SupportCaseStatus.RESOLVED:
        case.resolved_at = datetime.now(UTC)
    elif changes.get("status") == SupportCaseStatus.IN_PROGRESS:
        case.resolved_at = None
    case.updated_at = datetime.now(UTC)
    after = {k: (getattr(case, k).value if hasattr(getattr(case, k), "value") else str(getattr(case, k))) for k in changes}
    db.add(SupportCaseEvent(case_id=case.id, actor_admin_id=admin.id, event_type="case.updated",
        details=json.dumps({"before": before, "after": after}, sort_keys=True)))
    await db.commit()
    await db.refresh(case)
    return case_payload(case)


@router.post("/cases/{case_id}/notes", status_code=201)
async def add_case_note(case_id: UUID, data: NoteCreate, admin: CurrentAdmin, db: Db):
    require_support(admin)
    if data.visibility == "internal" and admin.role not in CASE_MANAGERS:
        raise HTTPException(status_code=403, detail="Only support leads and managers may create internal notes.")
    case = await db.get(SupportCase, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    require_case_access(admin, case)
    note = SupportCaseNote(case_id=case.id, author_admin_id=admin.id, visibility=data.visibility, body=data.body.strip())
    db.add(note)
    db.add(SupportCaseEvent(case_id=case.id, actor_admin_id=admin.id, event_type="case.note_added",
        details=json.dumps({"visibility": data.visibility})))
    await db.commit()
    return {"success": True}
