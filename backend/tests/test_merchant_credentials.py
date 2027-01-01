import pytest

from app.services.merchant_credentials import (
    digest_merchant_secret,
    issue_merchant_secret,
    verify_merchant_secret,
)


@pytest.mark.parametrize("environment", ["test", "live"])
def test_issued_secret_is_environment_scoped_and_verifiable(environment):
    issued = issue_merchant_secret(environment)
    assert issued.secret.startswith(f"sk_{environment}_")
    assert issued.secret.count(".") == 1
    assert issued.secret not in issued.digest
    assert verify_merchant_secret(issued.secret, issued.digest)


def test_secret_is_random_and_digests_are_not_reversible():
    first = issue_merchant_secret("test")
    second = issue_merchant_secret("test")
    assert first.secret != second.secret
    assert first.digest != second.digest
    assert len(first.digest) == 64


def test_wrong_secret_and_malformed_keys_are_rejected():
    issued = issue_merchant_secret("test")
    assert not verify_merchant_secret("sk_test_bad.invalid", issued.digest)
    assert not verify_merchant_secret("sk_live_" + issued.secret.split("_", 2)[2], issued.digest)
    key_id, raw_secret = issued.secret.removeprefix("sk_test_").split(".", 1)
    assert not verify_merchant_secret(f"sk_test_changed.{raw_secret}", issued.digest)
    assert not verify_merchant_secret(f"sk_test_{key_id}.changed-secret-value-that-is-long-enough", issued.digest)
    assert not verify_merchant_secret("not-a-key", issued.digest)
    assert not verify_merchant_secret("", issued.digest)


def test_digest_rejects_short_secret():
    with pytest.raises(ValueError):
        digest_merchant_secret("too-short", environment="test", key_id="test-key")


def test_unsupported_environment_is_rejected():
    with pytest.raises(ValueError):
        issue_merchant_secret("staging")  # type: ignore[arg-type]
