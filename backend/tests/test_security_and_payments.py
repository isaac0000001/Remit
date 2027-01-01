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


def test_customer_token_cannot_be_used_as_admin_token():
    from jwt.exceptions import InvalidTokenError

    token = create_access_token("customer-test-id")
    with pytest.raises(InvalidTokenError):
        decode_access_token(token, expected_type="admin_access")


def test_admin_token_is_separate_from_customer_token():
    from jwt.exceptions import InvalidTokenError

    token = create_access_token("admin-test-id", token_type="admin_access")
    assert decode_access_token(token, expected_type="admin_access")["sub"] == "admin-test-id"
    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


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


def test_all_backend_models_are_registered_for_migrations():
    from app.admin_models import AdminAuditEvent, AdminUser  # noqa: F401
    from app.beneficiary_models import Beneficiary  # noqa: F401
    from app.compliance_models import KYCRecord  # noqa: F401
    from app.crm_models import SupportCase, SupportCaseEvent, SupportCaseNote  # noqa: F401
    from app.internal_transfer_models import InternalWalletTransfer  # noqa: F401
    from app.models import Base
    from app.merchant_models import (  # noqa: F401
        Merchant,
        MerchantApiKey,
        MerchantCheckout,
        MerchantRefund,
    )
    from app.payment_models import Payment  # noqa: F401

    expected_tables = {
        "customers",
        "wallets",
        "ledger_accounts",
        "transfers",
        "ledger_transactions",
        "ledger_entries",
        "payments",
        "kyc_records",
        "admin_users",
        "admin_audit_events",
        "beneficiaries",
        "support_cases",
        "support_case_events",
        "support_case_notes",
        "merchants",
        "merchant_api_keys",
        "merchant_checkouts",
        "merchant_refunds",
        "internal_wallet_transfers",
    }

    assert set(Base.metadata.tables) == expected_tables


def test_merchant_owner_is_required_and_references_customer():
    from app.merchant_models import Merchant

    owner_column = Merchant.__table__.c.owner_customer_id
    assert owner_column.nullable is False
    assert {fk.target_fullname for fk in owner_column.foreign_keys} == {"customers.id"}


def test_initial_database_migration_exists():
    from pathlib import Path

    migration = (
        Path(__file__).parents[1]
        / "migrations"
        / "versions"
        / "20261222_0001_initial_schema.py"
    )

    assert migration.is_file()
    source = migration.read_text(encoding="utf-8")
    assert 'revision: str = "20261222_0001"' in source
    for table in (
        "customers",
        "wallets",
        "ledger_accounts",
        "transfers",
        "ledger_transactions",
        "ledger_entries",
        "payments",
        "kyc_records",
    ):
        assert f'"{table}"' in source


@pytest.mark.parametrize("app_env", ["development", "testing", "staging", "production"])
def test_checkout_is_disabled_in_every_environment_when_switch_is_off(monkeypatch, app_env):
    from fastapi import HTTPException

    from app.api.payments import require_payment_collection_enabled
    from app.config import settings

    monkeypatch.setattr(settings, "APP_ENV", app_env)
    monkeypatch.setattr(settings, "FLW_LIVE_PAYMENTS_ENABLED", False)

    with pytest.raises(HTTPException) as exc:
        require_payment_collection_enabled()

    assert exc.value.status_code == 503


def test_checkout_can_only_pass_guard_when_explicit_switch_is_on(monkeypatch):
    from app.api.payments import require_payment_collection_enabled
    from app.config import settings

    monkeypatch.setattr(settings, "FLW_LIVE_PAYMENTS_ENABLED", True)
    require_payment_collection_enabled()
