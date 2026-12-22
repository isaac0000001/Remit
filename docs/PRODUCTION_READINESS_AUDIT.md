# Remit production readiness audit

Branch: `production-hardening`
Base branch: `main`
Status: hardening in progress; not approved for live customer funds.

## Current verified state

- Next.js 15 frontend exists under `frontend/`.
- FastAPI backend exists under `backend/`.
- Customer registration and login endpoints exist.
- JWT access tokens and Argon2 password hashing are implemented.
- Wallet creation and double-entry ledger foundations exist.
- KYC submission and customer KYC lookup endpoints exist.
- Flutterwave checkout, provider verification and webhook handling exist.
- Verified payment settlement posts balanced debit/credit ledger entries in one database transaction.
- Payment settlement locks the payment row and uses a unique ledger reference to protect against duplicate webhook credits.
- An initial Alembic migration now covers customers, wallets, ledger accounts, transfers, ledger transactions, ledger entries, payments and KYC records.
- GitHub Actions now runs lint, Bandit, backend import checks, offline migration validation, migration application against a temporary PostgreSQL database, and database-backed tests.
- Latest verified backend CI run: 15 tests passed; lint, Bandit, imports and migration checks passed.
- The customer-facing dashboard still displays hard-coded sample balances, rates and transactions. It is a demo and is not connected to authenticated customer APIs.

## Remaining critical blockers

1. **Real database migration safety.** The initial migration has been tested against a clean temporary PostgreSQL database, not the existing hosted database. Inspect the real database and migration history, take and verify a backup, then decide whether a baseline or a reviewed migration is appropriate. Do not blindly run the initial migration against an existing database.
2. **Transfers and payouts are incomplete.** The current API does not yet provide a complete beneficiary, quote, transfer initiation, payout-provider orchestration, status tracking, reconciliation, retry, or reversal workflow. A ledger debit alone must never be treated as a completed payout.
3. **Admin and compliance operations are incomplete.** KYC submission exists, but secure admin authentication, role-based permissions, KYC/AML review, customer activation/suspension workflows, maker-checker approvals and tamper-evident audit logs still need implementation.
4. **Frontend is demo-only.** Replace all sample balances, exchange rates and transaction history with authenticated API data. Add registration, login, session handling, wallet funding, beneficiary and transfer flows only when their backend endpoints are complete.
5. **Payment-provider launch verification.** Automated tests use a fake provider response. Complete Flutterwave sandbox end-to-end tests, webhook delivery tests, reconciliation and settlement checks using provider-approved credentials before enabling live payments.
6. **Operational security and resilience.** Add rate limiting, abuse controls, account recovery and email verification, monitoring/alerting, backup/restore drills, dependency update policy, incident response and deployment rollback checks.
7. **Performance and accounting review.** Optimise wallet balance/history queries, add pagination, and independently review accounting invariants, concurrency, chargebacks, reversals and reconciliation.

## Release gates

- No real customer funds until legal/regulatory authorisation, partner contracts, KYC/AML and sanctions screening, independent security review and operating procedures are approved.
- Keep live payment collection disabled until provider credentials, webhook configuration, reconciliation, ledger posting and end-to-end sandbox tests pass.
- Never commit credentials, customer data, production database URLs or private keys.
- Never reset or replace an existing production database. Use reviewed migrations and verified backups.
- Keep `main` unchanged until the pull request has been reviewed and explicitly approved for merge.

## Next implementation sequence

1. Safely inspect the existing hosted database and establish its migration baseline.
2. Build admin authentication, role permissions, KYC/AML review and customer activation controls.
3. Implement beneficiary management, transfer quotes and idempotent transfer initiation.
4. Integrate an approved payout partner, then add settlement, reconciliation, retry and reversal workflows.
5. Connect the frontend to real authenticated APIs and remove all demo data.
6. Complete staging end-to-end tests, security review, backup/restore and deployment smoke tests.
7. Obtain required legal, regulatory and partner approvals before any live launch.
