from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from typing import Literal

MerchantKeyEnvironment = Literal["test", "live"]


@dataclass(frozen=True, slots=True)
class IssuedMerchantSecret:
    """One-time credential material returned when a key is created."""

    key_id: str
    environment: MerchantKeyEnvironment
    secret: str
    digest: str


def issue_merchant_secret(environment: MerchantKeyEnvironment) -> IssuedMerchantSecret:
    """Create a high-entropy secret; callers must reveal it only once."""
    if environment not in ("test", "live"):
        raise ValueError("Unsupported merchant key environment")

    key_id = secrets.token_urlsafe(9)
    raw_secret = secrets.token_urlsafe(32)
    prefix = "sk_test" if environment == "test" else "sk_live"
    secret = f"{prefix}_{key_id}.{raw_secret}"
    return IssuedMerchantSecret(
        key_id=key_id,
        environment=environment,
        secret=secret,
        digest=digest_merchant_secret(raw_secret),
    )


def digest_merchant_secret(raw_secret: str) -> str:
    """Digest a cryptographically random secret for one-way storage."""
    if not raw_secret or len(raw_secret) < 32:
        raise ValueError("Merchant secret is invalid")
    return hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()


def verify_merchant_secret(presented_key: str, stored_digest: str) -> bool:
    """Verify a presented key without storing or logging its raw secret."""
    if not presented_key or not stored_digest:
        return False
    try:
        parts = presented_key.split("_", 2)
        if len(parts) != 3 or parts[0] != "sk" or parts[1] not in {"test", "live"}:
            return False
        key_id, raw_secret = parts[2].split(".", 1)
        if not key_id or not raw_secret:
            return False
        candidate = digest_merchant_secret(raw_secret)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, stored_digest)
