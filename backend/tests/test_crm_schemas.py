from pydantic import ValidationError
import pytest

from app.crm_models import SupportCasePriority, SupportCaseStatus
from app.api.crm import CaseCreate, CaseUpdate, NoteCreate


def test_case_create_requires_customer_and_meaningful_description():
    with pytest.raises(ValidationError):
        CaseCreate(category="transfer", subject="Help", description="x")


def test_case_create_defaults_to_normal_priority():
    from uuid import uuid4
    case = CaseCreate(customer_id=uuid4(), category="transfer", subject="Transfer delayed", description="Customer reports a delay.")
    assert case.priority == SupportCasePriority.NORMAL


def test_case_update_accepts_valid_status():
    update = CaseUpdate(status=SupportCaseStatus.IN_PROGRESS)
    assert update.status == SupportCaseStatus.IN_PROGRESS


def test_note_visibility_is_restricted_to_known_values():
    with pytest.raises(ValidationError):
        NoteCreate(visibility="everyone", body="Internal detail")
    assert NoteCreate(visibility="internal", body="Review notes").visibility == "internal"

from types import SimpleNamespace

from fastapi import HTTPException

from app.api.crm import require_case_access


def test_support_agent_can_access_only_assigned_case():
    admin_id = "agent-1"
    admin = SimpleNamespace(id=admin_id, role="support_agent")
    assigned = SimpleNamespace(assigned_admin_id=admin_id)
    require_case_access(admin, assigned)


def test_support_agent_cannot_access_another_agents_case():
    admin = SimpleNamespace(id="agent-1", role="support_agent")
    unassigned = SimpleNamespace(assigned_admin_id="agent-2")
    with pytest.raises(HTTPException) as exc:
        require_case_access(admin, unassigned)
    assert exc.value.status_code == 404


def test_support_lead_can_access_unassigned_case():
    admin = SimpleNamespace(id="lead-1", role="support_lead")
    unassigned = SimpleNamespace(assigned_admin_id=None)
    require_case_access(admin, unassigned)
