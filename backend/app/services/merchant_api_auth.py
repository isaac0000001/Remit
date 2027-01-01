from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.merchant_models import Merchant, MerchantApiKey
from app.models import Customer, CustomerStatus
from app.services.merchant_credentials import verify_merchant_secret


def _unauthorized() -> HTTPException:
    # Keep all credential failures indistinguishable to avoid account/key enumeration.
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid merchant API credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def extract_merchant_key_id(presented_key: str) -> tuple[str, str]:
    """Return the environment and key id from a syntactically valid Remit key."""
    if not isinstance(presented_key, str) or len(presented_key) > 256:
        raise _unauthorized()
    parts = presented_key.split("_", 2)
    if len(parts) != 3 or parts[0] != "sk" or parts[1] not in {"test", "live"}:
        raise _unauthorized()
    key_id, separator, raw_secret = parts[2].partition(".")
    if not separator or not key_id or not raw_secret:
        raise _unauthorized()
    return parts[1], key_id


async def authenticate_merchant_api_key(
    db: AsyncSession,
    presented_key: str,
    *,
    required_scope: str,
    expected_environment: str | None = None,
) -> tuple[Merchant, MerchantApiKey]:
    """Authenticate a merchant key and enforce owner, merchant and key lifecycle state.

    The caller owns the surrounding transaction. The last-used timestamp is flushed
    but not committed here, so a request handler can commit it with its own work.
    """
    environment, key_id = extract_merchant_key_id(presented_key)
    if expected_environment is not None and environment != expected_environment:
        raise _unauthorized()

    result = await db.execute(
        select(MerchantApiKey, Merchant)
        .join(Merchant, Merchant.id == MerchantApiKey.merchant_id)
        .join(Customer, Customer.id == Merchant.owner_customer_id)
        .where(
            MerchantApiKey.key_id == key_id,
            MerchantApiKey.environment == environment,
            Customer.status == CustomerStatus.ACTIVE,
        )
    )
    record = result.one_or_none()
    if record is None:
        raise _unauthorized()

    key, merchant = record
    now = datetime.now(UTC)
    if key.revoked_at is not None:
        raise _unauthorized()
    if key.expires_at is not None and key.expires_at <= now:
        raise _unauthorized()
    if environment == "live" and merchant.status != "approved":
        raise _unauthorized()
    # Verify the secret before reporting scope denial, preventing a caller who only
    # knows a key ID from probing its permissions.
    if not verify_merchant_secret(presented_key, key.secret_digest):
        raise _unauthorized()
    if required_scope not in key.scopes:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The API key does not have permission for this operation.",
        )

    key.last_used_at = now
    await db.flush()
    return merchant, key
