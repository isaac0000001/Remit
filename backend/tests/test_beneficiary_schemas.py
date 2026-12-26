import pytest
from pydantic import ValidationError

from app.beneficiary_schemas import BeneficiaryCreate


def valid_payload():
    return {
        "full_name": "Ada Example",
        "country": "NG",
        "currency": "NGN",
        "payout_method": "bank_transfer",
        "provider": "partner_x",
        "provider_beneficiary_id": "partner-recipient-123",
        "account_last4": "1234",
    }


def test_beneficiary_schema_normalizes_country_currency_and_labels():
    data = BeneficiaryCreate(**{**valid_payload(), "country": "ng", "currency": "ngn"})
    assert data.country == "NG"
    assert data.currency == "NGN"


@pytest.mark.parametrize("last4", ["123", "12345", "12-4", "****"])
def test_beneficiary_rejects_invalid_account_last_four(last4):
    with pytest.raises(ValidationError):
        BeneficiaryCreate(**{**valid_payload(), "account_last4": last4})


def test_beneficiary_requires_partner_reference_not_full_account_number():
    payload = valid_payload()
    payload["provider_beneficiary_id"] = "12"
    with pytest.raises(ValidationError):
        BeneficiaryCreate(**payload)
