from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.merchant_models import Merchant, MerchantApiKey
from app.models import Customer, CustomerStatus
from app.services.merchant_credentials import (
    IssuedMerchantSecret,
    issue_merchant_secret,
)

ALLOWED_MERCHANT_SCOPES = frozenset(
    {
        "checkout:create",
        "checkout:read",
        "payments:read",
        "refunds:create",
        "refunds:read",
        "webhooks:read",
        "balance:read",
    }
)


def _forbidden() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Merchant resource not found.",
    )


async def create_merchant(
    db: AsyncSession,
    owner: Customer,
    *,
    legal_name: str,
    display_name: str,
    country: str,
) -> Merchant:
    """Create a pending-KYB merchant owned by an active customer."""
    if owner.status != CustomerStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="An active customer account is required.",
        )

    legal_name = legal_name.strip()
    display_name = display_name.strip()
    country = country.strip().upper()
    if not legal_name or len(legal_name) > 200:
        raise HTTPException(status_code=400, detail="Invalid legal name.")
    if not display_name or len(display_name) > 120:
        raise HTTPException(status_code=400, detail="Invalid display name.")
    if len(country) != 2 or not country.isascii() or not country.isalpha():
        raise HTTPException(status_code=400, detail="Country must be an ISO alpha-2 code.")

    merchant = Merchant(
        owner_customer_id=owner.id,
        legal_name=legal_name,
        display_name=display_name,
        country=country,
        status="pending_kyb",
    )
    db.add(merchant)
    await db.flush()
    return merchant


async def issue_api_key(
    db: AsyncSession,
    owner_customer_id: UUID,
    merchant_id: UUID,
    *,
    environment: str,
    scopes: list[str],
    expires_in_days: int | None = 90,
) -> tuple[MerchantApiKey, IssuedMerchantSecret]:
    """Issue a merchant key only for an active owner; live keys require KYB approval."""
    result = await db.execute(
        select(Merchant)
        .join(Customer, Customer.id == Merchant.owner_customer_id)
        .where(
            Merchant.id == merchant_id,
            Merchant.owner_customer_id == owner_customer_id,
            Customer.status == CustomerStatus.ACTIVE,
        )
    )
    merchant = result.scalar_one_or_none()
    if merchant is None:
        raise _forbidden()

    if environment not in {"test", "live"}:
        raise HTTPException(status_code=400, detail="Invalid key environment.")
    if environment == "live" and merchant.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Live API keys require approved merchant KYB.",
        )
    if not scopes or len(scopes) != len(set(scopes)):
        raise HTTPException(status_code=400, detail="At least one unique API scope is required.")
    if any(scope not in ALLOWED_MERCHANT_SCOPES for scope in scopes):
        raise HTTPException(status_code=400, detail="One or more API scopes are not permitted.")
    if expires_in_days is not None and (
        isinstance(expires_in_days, bool) or not 1 <= expires_in_days <= 365
    ):
        raise HTTPException(status_code=400, detail="Key expiry must be between 1 and 365 days.")

    issued = issue_merchant_secret(environment)
    key = MerchantApiKey(
        merchant_id=merchant.id,
        key_id=issued.key_id,
        environment=issued.environment,
        secret_digest=issued.digest,
        scopes=scopes,
        expires_at=(
            datetime.now(UTC) + timedelta(days=expires_in_days)
            if expires_in_days is not None
            else None
        ),
    )
    db.add(key)
    await db.flush()
    return key, issued


async def revoke_api_key(
    db: AsyncSession,
    owner_customer_id: UUID,
    merchant_id: UUID,
    key_id: str,
) -> MerchantApiKey:
    """Revoke only a key belonging to a merchant owned by the caller."""
    result = await db.execute(
        select(MerchantApiKey)
        .join(Merchant, Merchant.id == MerchantApiKey.merchant_id)
        .where(
            Merchant.id == merchant_id,
            Merchant.owner_customer_id == owner_customer_id,
            MerchantApiKey.key_id == key_id,
        )
        .with_for_update()
    )
    key = result.scalar_one_or_none()
    if key is None:
        raise _forbidden()
    if key.revoked_at is None:
        key.revoked_at = datetime.now(UTC)
        await db.flush()
    return key
