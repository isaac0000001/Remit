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
