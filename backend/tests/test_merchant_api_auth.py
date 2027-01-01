from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.services.merchant_api_auth import (
    authenticate_merchant_api_key,
    extract_merchant_key_id,
)
from app.services.merchant_credentials import issue_merchant_secret


def test_extract_merchant_key_id_accepts_test_and_live_keys():
    test_key = issue_merchant_secret("test")
    live_key = issue_merchant_secret("live")

    assert extract_merchant_key_id(test_key.secret) == ("test", test_key.key_id)
    assert extract_merchant_key_id(live_key.secret) == ("live", live_key.key_id)


@pytest.mark.parametrize(
    "value",
    [
        "",
        "not-a-key",
        "sk_prod_id.secret",
        "sk_test_missing_separator",
        "sk_test_.secret",
        "sk_live_id.",
        "x" * 257,
    ],
)
def test_extract_merchant_key_id_rejects_malformed_keys(value):
    with pytest.raises(HTTPException) as error:
        extract_merchant_key_id(value)
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_authentication_accepts_valid_active_key_and_updates_last_used():
    issued = issue_merchant_secret("test")
    key = SimpleNamespace(
        key_id=issued.key_id,
        environment="test",
        secret_digest=issued.digest,
        scopes=["checkout:create"],
        revoked_at=None,
        expires_at=datetime.now(UTC) + timedelta(days=1),
        last_used_at=None,
    )
    merchant = SimpleNamespace(status="pending_kyb")
    result = SimpleNamespace(one_or_none=lambda: (key, merchant))
    db = SimpleNamespace(execute=AsyncMock(return_value=result), flush=AsyncMock())

    authenticated_merchant, authenticated_key = await authenticate_merchant_api_key(
        db,
        issued.secret,
        required_scope="checkout:create",
    )

    assert authenticated_merchant is merchant
    assert authenticated_key is key
    assert key.last_used_at is not None
    db.flush.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("key_overrides", "merchant_status", "required_scope", "expected_status"),
    [
        ({"revoked_at": datetime.now(UTC)}, "approved", "checkout:create", 401),
        ({"expires_at": datetime.now(UTC) - timedelta(seconds=1)}, "approved", "checkout:create", 401),
        ({}, "pending_kyb", "checkout:create", 401),
        ({}, "approved", "refunds:create", 403),
    ],
)
async def test_authentication_rejects_invalid_key_state_or_scope(
    key_overrides,
    merchant_status,
    required_scope,
    expected_status,
):
    issued = issue_merchant_secret("live")
    values = {
        "key_id": issued.key_id,
        "environment": "live",
        "secret_digest": issued.digest,
        "scopes": ["checkout:create"],
        "revoked_at": None,
        "expires_at": datetime.now(UTC) + timedelta(days=1),
        "last_used_at": None,
    }
    values.update(key_overrides)
    key = SimpleNamespace(**values)
    merchant = SimpleNamespace(status=merchant_status)
    result = SimpleNamespace(one_or_none=lambda: (key, merchant))
    db = SimpleNamespace(execute=AsyncMock(return_value=result), flush=AsyncMock())

    with pytest.raises(HTTPException) as error:
        await authenticate_merchant_api_key(
            db,
            issued.secret,
            required_scope=required_scope,
        )

    assert error.value.status_code == expected_status
    db.flush.assert_not_awaited()


@pytest.mark.asyncio
async def test_authentication_checks_secret_before_returning_scope_denial():
    issued = issue_merchant_secret("test")
    key = SimpleNamespace(
        key_id=issued.key_id,
        environment="test",
        secret_digest=issued.digest,
        scopes=["checkout:create"],
        revoked_at=None,
        expires_at=None,
        last_used_at=None,
    )
    merchant = SimpleNamespace(status="approved")
    result = SimpleNamespace(one_or_none=lambda: (key, merchant))
    db = SimpleNamespace(execute=AsyncMock(return_value=result), flush=AsyncMock())

    invalid_secret = f"sk_test_{issued.key_id}.incorrect-secret"
    with pytest.raises(HTTPException) as error:
        await authenticate_merchant_api_key(
            db,
            invalid_secret,
            required_scope="refunds:create",
        )

    assert error.value.status_code == 401
    db.flush.assert_not_awaited()


@pytest.mark.asyncio
async def test_authentication_rejects_secret_mismatch():
    issued = issue_merchant_secret("test")
    key = SimpleNamespace(
        key_id=issued.key_id,
        environment="test",
        secret_digest="0" * 64,
        scopes=["checkout:create"],
        revoked_at=None,
        expires_at=None,
        last_used_at=None,
    )
    merchant = SimpleNamespace(status="approved")
    result = SimpleNamespace(one_or_none=lambda: (key, merchant))
    db = SimpleNamespace(execute=AsyncMock(return_value=result), flush=AsyncMock())

    with pytest.raises(HTTPException) as error:
        await authenticate_merchant_api_key(
            db,
            issued.secret,
            required_scope="checkout:create",
        )

    assert error.value.status_code == 401
    db.flush.assert_not_awaited()
