from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.payment_schemas import PaymentCreate
from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_and_verification():
    password = "Correct-Horse-Battery-42!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("incorrect-password", hashed)


def test_access_token_round_trip():
    token = create_access_token("customer-test-id")
    payload = decode_access_token(token)

    assert payload["sub"] == "customer-test-id"
    assert payload["type"] == "access"
    assert payload["iss"] == "remit-api"


def test_invalid_access_token_is_rejected():
    from jwt.exceptions import InvalidTokenError

    with pytest.raises(InvalidTokenError):
        decode_access_token("not-a-valid-token")


def test_payment_create_accepts_positive_amount_and_three_letter_currency():
    payment = PaymentCreate(amount=Decimal("25.50"), currency="EUR")

    assert payment.amount == Decimal("25.50")
    assert payment.currency == "EUR"


@pytest.mark.parametrize("amount", ["0", "-1", "-0.01"])
def test_payment_create_rejects_non_positive_amount(amount):
    with pytest.raises(ValidationError):
        PaymentCreate(amount=Decimal(amount), currency="EUR")


def test_payment_create_rejects_invalid_currency_length():
    with pytest.raises(ValidationError):
        PaymentCreate(amount=Decimal("10.00"), currency="EURO")
