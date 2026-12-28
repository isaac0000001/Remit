# Remit Enterprise Delivery Plan

**Repository:** `isaac0000001/Remit`  
**Working branch:** `production-hardening`  
**Base branch:** `main`  
**Status:** Engineering hardening in progress. Not approved for production money movement.

## Executive objective

Build Remit as a secure, resilient, auditable remittance platform. The platform must preserve financial correctness under retries, duplicate provider events, concurrency, partial outages, and operational mistakes. A successful web deployment or passing unit test suite is not evidence of regulatory readiness or permission to handle customer funds.

## Verified engineering baseline (2026-12-26)

- FastAPI backend and Next.js 15 frontend are present.
- Customer registration/login, JWT authentication, Argon2 password hashing, wallet/ledger foundations, KYC records, administrator authentication, beneficiary records, and customer-scoped transfer history endpoints exist on the hardening branch.
- Flutterwave checkout and webhook verification/settlement code exists. Live payment collection is configured off by default.
- Ledger posting checks debit/credit balance per currency and locks ledger accounts while posting.
- Payment settlement verifies provider transaction details and uses a database transaction plus row locks to prevent duplicate settlement.
- The latest checked GitHub Actions run for commit `81c461d7903006c26016fdc33c5535bdd81f5c14` completed successfully. Backend lint/format, Bandit, import checks, offline migration validation, temporary PostgreSQL migration application, and automated tests passed.
- The working branch is `production-hardening`; the open draft PR #1 targets `main`. The default branch has not been changed by this work.

## Critical gaps to close

### P0 — Protect users, money, and deployment boundaries

1. Replace browser `sessionStorage` bearer-token storage with a server-managed session using Secure, HttpOnly, SameSite cookies and CSRF protection. Keep provider secrets and privileged operations server-side.
2. Add distributed rate limiting and abuse controls for customer/admin login, registration, password recovery, payment initiation, and sensitive account changes. Use a shared store such as Redis; define explicit behavior when the limiter is unavailable.
3. Add MFA for all administrators, step-up authentication for sensitive actions, session revocation, account recovery, and login anomaly controls.
4. Enforce maker-checker approval for high-risk operations (manual adjustments, payout release, KYC overrides, refunds, and limit changes).
5. Review public repository exposure and enable branch protection/rulesets, dependency/security alerts, secret scanning, and required CI checks. Never commit credentials or customer data.
6. Keep live deposits and payouts disabled until all release gates below are signed off.

### P1 — Financial correctness and remittance execution

1. Complete a formal accounting design: chart of accounts, currency-specific balancing, immutable posted entries, reversals instead of edits, suspense handling, fees, FX gain/loss, and period-close controls.
2. Add idempotency keys to every money-moving command and persist request/result identity with a uniqueness constraint.
3. Implement transfer state machine and outbox pattern so transfer creation, ledger reservation, provider submission, callbacks, and status transitions are recoverable and auditable.
4. Implement beneficiary verification with a licensed payout partner. Do not permit payout to an unverified beneficiary.
5. Integrate trusted, timestamped FX quotes with spread/fee disclosure, quote expiry, and persisted quote snapshots. Do not display hard-coded rates as live.
6. Implement payout orchestration, provider status polling/webhooks, settlement matching, retries with bounded policies, refunds, reversals, and exception queues. A ledger debit alone is never proof of payout.
7. Add daily provider/bank reconciliation, automated mismatch detection, and finance-controlled resolution.

### P1 — Compliance and financial crime controls

1. Define supported corridors, legal entities, licensing/agent model, customer types, and permitted products before enabling a corridor.
2. Integrate approved KYC identity verification and ongoing refresh.
3. Integrate sanctions, PEP, adverse-media and watchlist screening as legally appropriate; retain screening evidence and review decisions.
4. Add transaction monitoring rules, velocity/limit controls, risk scoring, case queues, escalation, suspicious activity reporting workflows, and record retention.
5. Add jurisdiction-specific disclosures, receipts, complaints handling, privacy notices, and data retention/deletion policies.
6. Restrict access to sensitive KYC documents and PII; encrypt in transit and at rest and maintain least-privilege access.

### P2 — Enterprise operations and resilience

1. Add structured logs, metrics, traces, correlation IDs, dashboards, alerting, and a documented on-call/incident process.
2. Add database backup verification and tested restore drills; define RPO/RTO and recovery ownership.
3. Add deployment approvals, environment separation, rollback procedure, migration review, and change audit.
4. Add load, soak, concurrency, failure-injection, and disaster-recovery tests.
5. Add API versioning policy, OpenAPI contract checks, frontend type/build checks, dependency pinning, SBOM and vulnerability scanning.
6. Add operational reporting for transfers, settlement, fees, liquidity, reconciliation breaks, compliance cases, and support actions.

## Required validation before each release

- Backend and frontend CI pass on the exact release commit.
- PostgreSQL integration and concurrency tests cover duplicate requests, concurrent webhooks, insufficient funds, reversals, and provider timeouts.
- Provider sandbox tests cover success, pending, failure, duplicate and out-of-order webhooks, mismatched amount/currency/reference, refunds, and reconciliation.
- Database migration is reviewed against the actual hosted schema and migration history; a backup is created and restore is verified before any production migration.
- Security review covers authentication/session handling, authorization boundaries, secrets, dependency vulnerabilities, rate limiting, audit integrity, and PII exposure.
- Compliance and legal owners approve the entity, corridors, licenses/partner arrangements, KYC/AML program, sanctions controls, disclosures, and operating procedures.
- Finance/operations approve settlement and reconciliation procedures and exception handling.

## Non-negotiable safety controls

- Do not run migrations against the hosted production database without schema inspection, a reviewed migration plan, a verified backup, and explicit approval.
- Do not create production administrator credentials or expose admin bootstrap endpoints publicly.
- Do not enable live payment flags or payout execution without explicit approval and completed provider/compliance/security gates.
- Do not accept, store, or transmit full payment-card data; use provider-hosted/tokenized payment flows.
- Do not represent pending, submitted, or debited transfers as completed payouts.
- Do not merge the hardening branch into `main` or deploy production without explicit approval.

## Immediate engineering sequence

1. Implement HttpOnly-cookie/BFF authentication and CSRF protection; remove client-side token persistence.
2. Add Redis-backed rate limiting and admin MFA/session controls.
3. Add a frontend CI workflow (install lockfile, lint, type-check, build) and pin dependencies.
4. Add transfer idempotency and an outbox-backed transfer state machine, initially with payout execution disabled.
5. Add beneficiary verification contract and provider sandbox test suite.
6. Complete hosted-database schema/migration review without applying changes.
7. Run an independent security and compliance readiness review before any real-money pilot.
