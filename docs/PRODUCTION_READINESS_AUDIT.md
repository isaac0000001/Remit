# Remit production readiness audit

Branch: production-hardening
Base: main

## Current verified state

- Next.js 15 frontend exists under `frontend/`.
- FastAPI backend exists under `backend/`.
- Customer registration/login endpoints exist.
- JWT access tokens and Argon2 password hashing exist.
- Wallet creation and a double-entry ledger foundation exist.
- KYC submission endpoints exist.
- Flutterwave checkout and webhook code exist.
- Frontend dashboard still uses hard-coded sample balances, rates, and transactions.

## Critical blockers found in the inspected code

1. **Payment settlement is incomplete.** The payment verification path changes a payment to successful but does not post a corresponding balanced ledger transaction to credit the customer's wallet. A successful provider payment must never be treated as wallet funds until provider verification and an atomic, idempotent ledger posting complete.
2. **Webhook processing needs stronger idempotency and concurrency protection.** The webhook currently looks up a payment without locking it before verification/update. Provider event retries and concurrent callbacks must not create duplicate credits.
3. **Alembic metadata is incomplete.** `backend/migrations/env.py` imports only `app.models.Base`; payment and compliance model modules must also be imported before migrations are generated so their tables are included.
4. **Wallet ledger balance retrieval is inefficient.** It performs a transaction query for every ledger entry. Replace with a single joined/aggregated query and add pagination to ledger history.
5. **The customer-facing dashboard is demo-only.** It displays hard-coded balance, transactions, and illustrative exchange rates; these must be removed and replaced with authenticated API data.
6. **Transfers are not yet a complete usable product.** The current inspected API exposes wallet creation and balance only. Beneficiary management, transfer quotes, transfer initiation, payout orchestration, status tracking, reconciliation, and safe failure/reversal flows remain to be implemented and tested.
7. **Production controls need verification.** Add and run automated backend/frontend tests, migration checks, dependency/security scanning, rate limiting, audit logging, backup/restore checks, monitoring, and deployment smoke tests before any live release.

## Release gates

- No real customer funds until legal/regulatory authorisation, partner contracts, KYC/AML and sanctions screening, independent security review, and operational procedures are approved.
- Keep live payment collection disabled until provider credentials, webhook configuration, reconciliation, ledger posting, and end-to-end sandbox tests pass.
- Never commit credentials, customer data, production database URLs, or private keys.
- Do not reset or replace the existing production database. Use reviewed, reversible migrations and take verified backups before schema changes.

## Work plan

1. Repair and test the accounting/payment settlement boundary.
2. Complete migrations and data integrity constraints.
3. Implement authenticated customer APIs and connect the frontend.
4. Complete beneficiary, transfer, quote, payout, and reconciliation workflows.
5. Add admin operations, KYC/AML review, audit trails, and fraud/risk controls.
6. Add CI security/testing gates and deployment/rollback documentation.
7. Perform staging end-to-end and independent pre-launch verification.
