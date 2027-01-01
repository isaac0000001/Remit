from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.api.merchants import ApiKeyCreate, ApiKeyResponse, MerchantCreate


def test_merchant_create_validates_and_normalizes_at_service_boundary():
    data = MerchantCreate(
        legal_name="Example Holdings Ltd",
        display_name="Example",
        country="NG",
    )
    assert data.country == "NG"


@pytest.mark.parametrize("environment", ["sandbox", "production", ""])
def test_api_key_create_rejects_unknown_environment(environment):
    with pytest.raises(ValidationError):
        ApiKeyCreate(environment=environment, scopes=["checkout:create"])


def test_api_key_create_rejects_invalid_expiry():
    with pytest.raises(ValidationError):
        ApiKeyCreate(
            environment="test",
            scopes=["checkout:create"],
            expires_in_days=0,
        )


def test_api_key_list_response_contains_no_secret_or_digest():
    response = ApiKeyResponse(
        key_id="key_123",
        environment="test",
        scopes=["checkout:create"],
        created_at=datetime.now(UTC),
        expires_at=None,
        revoked_at=None,
        last_used_at=None,
    )
    payload = response.model_dump()
    assert "secret" not in payload
    assert "secret_digest" not in payload
    assert payload["key_id"] == "key_123"
