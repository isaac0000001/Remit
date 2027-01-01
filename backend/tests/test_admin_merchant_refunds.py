import pytest
from pydantic import ValidationError

from app.api.admin_merchant_refunds import RefundAuthorization, RefundReviewDecision


def test_refund_review_requires_explicit_approve_or_reject_and_reason():
    approved = RefundReviewDecision(decision="approve", reason="Verified customer request")
    rejected = RefundReviewDecision(decision="reject", reason="Insufficient evidence")

    assert approved.decision == "approve"
    assert rejected.decision == "reject"


@pytest.mark.parametrize(
    "payload",
    [
        {"decision": "execute", "reason": "Not a review decision"},
        {"decision": "approve", "reason": "   "},
        {"decision": "reject", "reason": "no"},
    ],
)
def test_refund_review_rejects_invalid_decisions_or_reasons(payload):
    with pytest.raises(ValidationError):
        RefundReviewDecision(**payload)


def test_refund_authorization_requires_a_reason():
    authorization = RefundAuthorization(reason="Second administrator approval")
    assert authorization.reason == "Second administrator approval"


def test_refund_authorization_rejects_blank_reason():
    with pytest.raises(ValidationError):
        RefundAuthorization(reason="     ")


def test_refund_review_rejects_whitespace_only_reason():
    with pytest.raises(ValidationError):
        RefundReviewDecision(decision="approve", reason="     ")
