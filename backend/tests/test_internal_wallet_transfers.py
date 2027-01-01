from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.internal_transfer_schemas import InternalWalletTransferCreate
from app.services.internal_transfers import customer_id_from_remit_id, remit_id_for


def test_remit_id_is_stable_and_round_trips():
    customer_id = uuid4()
    public_id = remit_id_for(customer_id)
    assert public_id == f"RM{customer_id.hex.upper()}"
    assert customer_id_from_remit_id(public_id) == customer_id


@pytest.mark.parametrize("value", ["", "RM123", "XX" + "A" * 32, "RM" + "Z" * 32])
def test_invalid_remit_id_is_rejected(value):
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        customer_id_from_remit_id(value)
    assert exc.value.status_code == 404


def test_transfer_schema_requires_positive_amount_and_valid_remit_id():
    data = InternalWalletTransferCreate(
        recipient_remit_id="RM" + "A" * 32,
        sender_wallet_id=uuid4(),
        amount=Decimal("12.34000000"),
    )
    assert data.amount == Decimal("12.34000000")

    with pytest.raises(ValidationError):
        InternalWalletTransferCreate(
            recipient_remit_id="RM" + "A" * 32,
            sender_wallet_id=uuid4(),
            amount=Decimal("0"),
        )
