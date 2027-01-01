import pytest
from pydantic import ValidationError

from decimal import Decimal
from uuid import uuid4

from app.api.merchant_refunds import RefundCreate, RefundResponse


def test_refund_request_requires_positive_amount_and_reason():
    from uuid import uuid4

    request = RefundCreate(
        checkout_id=uuid4(),
        amount="12.50",
        reason="Customer requested cancellation",
    )
    assert str(request.amount) == "12.50"


@pytest.mark.parametrize(
    "payload",
    [
        {"amount": "0", "reason": "Refund", "checkout_id": "00000000-0000-0000-0000-000000000001"},
        {"amount": "-1", "reason": "Refund", "checkout_id": "00000000-0000-0000-0000-000000000001"},
        {"amount": "1", "reason": "x", "checkout_id": "00000000-0000-0000-0000-000000000001"},
        {"amount": "1", "reason": "   ", "checkout_id": "00000000-0000-0000-0000-000000000001"},
    ],
)
def test_refund_request_rejects_invalid_values(payload):
    with pytest.raises(ValidationError):
        RefundCreate(**payload)



def test_refund_response_keeps_persisted_reference():
    reference = "RMT-REF-ABC123"
    response = RefundResponse(
        refund_id=uuid4(),
        refund_ref=reference,
        checkout_id=uuid4(),
        amount=Decimal("10.00"),
        currency="USD",
        reason="Customer requested cancellation",
        status="requested",
    )

    assert response.refund_ref == reference
