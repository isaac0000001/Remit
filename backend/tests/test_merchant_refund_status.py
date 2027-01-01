from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from app.api.merchant_refunds import RefundResponse


def test_merchant_refund_response_exposes_lifecycle_timestamps_without_internal_admin_ids():
    now = datetime.now(UTC)
    response = RefundResponse(
        refund_id=uuid4(),
        refund_ref="RMT-REF-TEST",
        checkout_id=uuid4(),
        amount=Decimal("25.00"),
        currency="GBP",
        reason="Customer returned the item",
        status="authorized",
        created_at=now,
        updated_at=now,
        reviewed_at=now,
        authorized_at=now,
    )

    payload = response.model_dump()
    assert payload["status"] == "authorized"
    assert payload["created_at"] == now
    assert payload["reviewed_at"] == now
    assert payload["authorized_at"] == now
    assert "reviewed_by_admin_id" not in payload
    assert "authorized_by_admin_id" not in payload
    assert "review_reason" not in payload


def test_merchant_refund_response_supports_pending_request_without_review_timestamps():
    response = RefundResponse(
        refund_id=uuid4(),
        refund_ref="RMT-REF-PENDING",
        checkout_id=uuid4(),
        amount=Decimal("10.00"),
        currency="NGN",
        reason="Duplicate purchase",
        status="requested",
    )

    assert response.reviewed_at is None
    assert response.authorized_at is None
