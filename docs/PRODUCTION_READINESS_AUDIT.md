# Remit production readiness audit

Branch reviewed: `main`
Status: engineering foundation is progressing; **not approved for live customer funds or public money-movement launch**.

This audit records repository and CI evidence. It does not imply that hosted infrastructure, external provider accounts, regulatory permissions, production secrets, or operational procedures have been provisioned.

## Verified repository state

- Next.js frontend exists under `frontend/`; FastAPI backend exists under `backend/`.
- Customer authentication uses JWT access tokens and Argon2 password hashing. Administrator authentication is separate from customer authentication, with server-side role checks.
- Wallet and double-entry ledger foundations exist. Payment settlement code verifies provider events and posts balanced ledger entries transactionally, with duplicate-webhook protections.
- KYC submission/review, customer activation/suspension controls, beneficiary records, customer-scoped transfer history/detail, and administrator audit-event records exist.
- Beneficiary records accept a partner-issued reference and last four account characters; the application does not persist full bank-account numbers. Beneficiaries are not payout-ready until a real partner verification flow is implemented.
- Database migrations exist for the current application schema. CI validates migrations and applies them to a temporary PostgreSQL service; this is not evidence that a hosted production database has been provisioned or migrated.
- Redis-backed atomic fixed-window rate limiting is merged on `main` for customer login, administrator login, and registration. Limits are 10/900 seconds, 5/900 seconds, and 5/3600 seconds respectively. Client IP values are SHA-256 hashed in Redis keys.
- In production, the rate limiter fails closed with HTTP 503 if Redis is unavailable or not configured. In non-production it fails open. The middleware does not trust arbitrary `X-Forwarded-For` values.
- Post-merge GitHub Actions run 53029861503 completed successfully: frontend build/type checks and backend quality/security/import checks, migration validation, temporary-PostgreSQL migration application, and automated tests all passed.
- The customer dashboard still contains demo/sample financial data and is not yet a live authenticated customer experience.

## Current critical blockers

1. **Hosted database and migration governance.** A dedicated Remit Neon project has not been provisioned. Do not assume a production database exists. Before applying migrations to any real database, inspect its schema and migration history, take and verify a backup, and approve a reviewed migration plan. Never blindly run an initial migration against an existing database.
2. **Administrator MFA and privileged-action controls.** MFA is not implemented. Maker-checker approval for sensitive actions and technically tamper-evident audit retention are also outstanding. Audit-event rows should not be described as immutable.
3. **Trusted proxy configuration.** Rate limiting currently uses the request client address and intentionally ignores untrusted forwarding headers. Before production, configure the hosting proxy trust boundary and verify the application receives the correct client IP. Do not simply trust arbitrary forwarded headers.
4. **Transfer and payout lifecycle.** There is no complete approved-provider orchestration for beneficiary verification, trusted live FX quotes, transfer initiation, payout, settlement, reconciliation, retries, reversals, or exception handling. A ledger debit must never be represented as a completed payout.
5. **Frontend integration.** Remove demo balances, rates, and transaction records. Connect screens to authenticated, customer-scoped APIs and implement complete session/error states only as backend capabilities become available.
6. **Payment-provider verification.** Complete provider sandbox end-to-end tests, webhook delivery and signature checks, reconciliation, duplicate-event handling, and settlement verification with provider-approved credentials. Live payments must remain disabled until these gates pass.
7. **Operational resilience.** Production monitoring, alerting, backup/restore drills, incident response, deployment rollback, dependency patching, secrets management, and capacity testing require implementation and verification.
8. **Security and compliance approval.** Independent security review, KYC/AML and sanctions-screening operations, partner contracts, jurisdiction-specific legal/regulatory authorisations, and documented operating procedures are required before live money movement.
9. **Repository governance.** Main-branch protection was observed disabled during the previous repository inspection. Enable required pull-request reviews and successful CI checks before relying on protected-branch controls.

## Release rules

- Keep real-money transfers and live payment collection disabled until every relevant technical, provider, operational, legal, regulatory, and partner gate is approved.
- Never commit credentials, customer data, production database URLs, or private keys.
- Never reset or replace a production database. Use reviewed migrations and verified backups.
- Do not claim a production launch based only on a successful frontend build or CI run.
- Distinguish code merged, checks passed, infrastructure provisioned, provider integration verified, and production deployment verified as separate states.

## Recommended implementation sequence

1. Continue database-independent security and reliability work, while keeping hosted database provisioning deferred until it is available.
2. Design and implement administrator MFA with encrypted TOTP secrets, recovery-code hashing, replay protection, safe enrolment, and recovery procedures; add migration and tests without risking administrator lockout.
3. Add maker-checker approval and tamper-evident audit controls for privileged operations.
4. Configure and test trusted proxy/client-IP handling for the eventual hosting environment.
5. Complete provider sandbox workflows, trusted FX, beneficiary verification, idempotent transfer orchestration, payout, reconciliation, retries, and reversals.
6. Replace frontend demo data with authenticated backend data and end-to-end session flows.
7. Provision staging/production infrastructure, inspect database state, verify backups, apply reviewed migrations, and perform restore and deployment smoke tests.
8. Complete independent security review and obtain required legal, regulatory, and partner approvals before enabling live funds.

## Existing administrator and compliance capabilities

A separate administrator identity table and JWT token type are present. Customer access tokens are rejected by administrator routes. Administrator roles are checked server-side. Compliance APIs support paginated KYC queue review, KYC/AML decisions, and customer status changes. Customer activation is blocked unless KYC is approved, AML is clear, and email verification is complete. Administrator actions create audit-event records.

The first administrator is provisioned through the controlled `backend/scripts/create_admin.py` command using environment variables from a trusted deployment shell. There is no public administrator-registration endpoint. Do not run the bootstrap command against a production database until its schema and migration history are verified and a backup is confirmed.

## Existing beneficiary and transfer read capabilities

Authenticated beneficiary create, list, and deactivate endpoints are present. Access is restricted to active, email-verified customers with approved KYC and clear AML status. Beneficiary records are scoped to their owning customer. The API stores a partner-issued beneficiary reference and the final four account characters only. Partner-side verification is not implemented, so beneficiaries must not yet be used for payouts.

Customer transfer history is available through paginated `GET /transfers` and customer-owned `GET /transfers/{transfer_id}` endpoints. These are read-only status endpoints; they do not initiate or settle a payout.

## Rate-limiting implementation notes

The Redis-backed rate limiter is merged on `main`. It applies to `POST /auth/login`, `POST /admin/login`, and `POST /auth/register`. Redis is initialized and checked through the FastAPI lifespan. Production fails closed when Redis is missing or unavailable; non-production fails open. The limiter does not consume request bodies and does not trust arbitrary `X-Forwarded-For` headers. Production readiness still depends on provisioning Redis and configuring a verified trusted-proxy boundary.
