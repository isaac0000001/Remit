from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models import CustomerStatus
from app.services.merchant_onboarding import (
    create_merchant,
    issue_api_key,
    revoke_api_key,
)


@pytest.mark.anyio
async def test_create_merchant_starts_pending_kyb_and_normalizes_country():
    db = MagicMock()
    db.flush = AsyncMock()
    owner = SimpleNamespace(id=uuid4(), status=CustomerStatus.ACTIVE)

    merchant = await create_merchant(
        db,
        owner,
        legal_name=" Example Limited ",
        display_name=" Example ",
        country="ng",
    )

    assert merchant.status == "pending_kyb"
    assert merchant.country == "NG"
    assert merchant.owner_customer_id == owner.id
    db.add.assert_called_once_with(merchant)
    db.flush.assert_awaited_once()


@pytest.mark.anyio
async def test_create_merchant_rejects_non_ascii_country_code():
    db = MagicMock()
    owner = SimpleNamespace(id=uuid4(), status=CustomerStatus.ACTIVE)

    with pytest.raises(HTTPException) as error:
        await create_merchant(
            db, owner, legal_name="Example Ltd",
            display_name="Example", country="ＮＧ",
        )

    assert error.value.status_code == 400
    db.add.assert_not_called()


@pytest.mark.anyio
async def test_inactive_customer_cannot_create_merchant():
    db = MagicMock()
    owner = SimpleNamespace(id=uuid4(), status=CustomerStatus.PENDING)

    with pytest.raises(HTTPException) as error:
        await create_merchant(
            db, owner, legal_name="Example Ltd",
            display_name="Example", country="NG",
        )

    assert error.value.status_code == 403
    db.add.assert_not_called()


@pytest.mark.anyio
async def test_inactive_owner_cannot_issue_api_key():
    db = MagicMock()
    db.execute = AsyncMock(
        return_value=SimpleNamespace(scalar_one_or_none=lambda: None)
    )

    with pytest.raises(HTTPException) as error:
        await issue_api_key(
            db, uuid4(), uuid4(), environment="test",
            scopes=["checkout:create"],
        )

    assert error.value.status_code == 404
    db.add.assert_not_called()


@pytest.mark.anyio
async def test_live_key_is_blocked_until_kyb_approval():
    db = MagicMock()
    db.execute = AsyncMock(
        return_value=SimpleNamespace(
            scalar_one_or_none=lambda: SimpleNamespace(status="pending_kyb")
        )
    )

    with pytest.raises(HTTPException) as error:
        await issue_api_key(
            db, uuid4(), uuid4(), environment="live",
            scopes=["checkout:create"],
        )

    assert error.value.status_code == 403
    db.add.assert_not_called()


@pytest.mark.anyio
async def test_test_key_issuance_stores_digest_not_plaintext():
    db = MagicMock()
    merchant_id = uuid4()
    owner_id = uuid4()
    db.execute = AsyncMock(
        return_value=SimpleNamespace(
            scalar_one_or_none=lambda: SimpleNamespace(
                id=merchant_id, status="pending_kyb"
            )
        )
    )
    db.flush = AsyncMock()

    key, issued = await issue_api_key(
        db, owner_id, merchant_id, environment="test",
        scopes=["checkout:create", "checkout:read"],
    )

    assert key.secret_digest == issued.digest
    assert issued.secret.startswith("sk_test_")
    assert issued.secret not in key.secret_digest
    assert key.scopes == ["checkout:create", "checkout:read"]
    assert key.expires_at > datetime.now(UTC)
    db.add.assert_called_once_with(key)
    db.flush.assert_awaited_once()


@pytest.mark.anyio
async def test_api_key_rejects_unknown_scope():
    db = MagicMock()
    db.execute = AsyncMock(
        return_value=SimpleNamespace(
            scalar_one_or_none=lambda: SimpleNamespace(status="approved")
        )
    )

    with pytest.raises(HTTPException) as error:
        await issue_api_key(
            db, uuid4(), uuid4(), environment="test",
            scopes=["admin:all"],
        )

    assert error.value.status_code == 400
    db.add.assert_not_called()


@pytest.mark.anyio
async def test_revoke_key_is_idempotent():
    db = MagicMock()
    db.flush = AsyncMock()
    key = SimpleNamespace(revoked_at=None)
    db.execute = AsyncMock(
        return_value=SimpleNamespace(scalar_one_or_none=lambda: key)
    )

    result = await revoke_api_key(db, uuid4(), uuid4(), "key-id")

    assert result.revoked_at is not None
    db.flush.assert_awaited_once()

    db.flush.reset_mock()
    result = await revoke_api_key(db, uuid4(), uuid4(), "key-id")
    assert result.revoked_at is not None
    db.flush.assert_not_awaited()
