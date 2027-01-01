from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.merchant_api_auth import authenticate_merchant_api_key

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class MerchantApiPrincipal:
    merchant_id: UUID
    key_id: str
    environment: str
    scopes: tuple[str, ...]


def require_merchant_scope(
    required_scope: str,
    *,
    expected_environment: str | None = None,
) -> Callable:
    """Build a FastAPI dependency enforcing merchant API-key scope and environment."""

    async def dependency(
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
        db: AsyncSession = Depends(get_db),
    ) -> MerchantApiPrincipal:
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid merchant API credentials.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        merchant, key = await authenticate_merchant_api_key(
            db,
            credentials.credentials,
            required_scope=required_scope,
            expected_environment=expected_environment,
        )
        # Persist last_used_at before the endpoint runs; read-only merchant
        # endpoints may otherwise close the session without committing it.
        await db.commit()
        return MerchantApiPrincipal(
            merchant_id=merchant.id,
            key_id=key.key_id,
            environment=key.environment,
            scopes=tuple(key.scopes),
        )

    return dependency
