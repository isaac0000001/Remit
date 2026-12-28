# Remit

**Secure international remittance and payments platform — engineering in progress**

Remit is being developed as a multi-currency remittance platform with customer wallets, beneficiary management, payment collection, transfer orchestration, compliance workflows and auditable double-entry accounting.

> **Production status:** Not approved for live customer funds. The current customer dashboard contains demonstration data, and payout execution, live FX, reconciliation and several compliance/operational controls remain incomplete. Payment collection is disabled by default.

## Product direction

Remit's primary corridor strategy is international senders in the **United Kingdom, United States, Canada, United Arab Emirates and Europe** sending to **Nigeria first, followed by other approved African receiving markets**. European countries and African destinations must be onboarded country by country; "Europe" and "Africa" are not single regulatory or payment jurisdictions. See [International Corridor Strategy](docs/INTERNATIONAL_CORRIDOR_STRATEGY.md).

The platform is designed to support a controlled, corridor-by-corridor rollout. Planned payment capabilities include:

- **Bank cards:** provider-hosted or tokenised card payments. Remit must never collect or store raw card numbers, CVV/CVC or magnetic-stripe data.
- **Bank and wallet funding:** deposits through approved payment providers, with server-side transaction verification and ledger settlement.
- **International transfers:** beneficiary-based payouts through licensed, contractually approved payout partners.
- **Digital assets:** crypto on/off-ramp integrations only through appropriately licensed providers, with wallet screening, sanctions controls, transaction monitoring and jurisdictional eligibility checks.
- **Gift cards:** gift-card purchase/redemption only through authorised distributors and issuer-approved APIs. Gift-card balances and codes must not be treated as cash or accepted as a substitute for KYC/AML controls.

These are product targets, not a claim that every rail is currently implemented or enabled. Provider availability, licensing, supported countries, currencies, fees and limits must be confirmed before each integration is released.

## Current architecture

| Layer | Technology |
|---|---|
| Web application | Next.js 15, React 19, TypeScript |
| API | Python, FastAPI |
| Data access | SQLAlchemy async ORM |
| Database | PostgreSQL; Neon is the target managed Postgres provider |
| Migrations | Alembic |
| Password hashing | Argon2 via pwdlib |
| Payment provider currently integrated | Flutterwave |
| Automated checks | GitHub Actions, pytest, Ruff, Bandit, Next.js build |

Repository layout:

```text
.
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── services/
│   │   └── ...
│   ├── migrations/
│   ├── scripts/
│   ├── tests/
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/
│   ├── app/
│   ├── components/
│   └── lib/
├── docs/
└── .github/workflows/
```

## Core engineering controls

- Customer and administrator identities use separate authentication boundaries.
- Passwords are hashed with Argon2.
- Customer browser sessions are being moved to Secure, HttpOnly, SameSite cookies; access tokens should not be exposed to browser JavaScript.
- Payment provider transactions are verified server-to-server before settlement.
- Ledger settlement uses balanced debit/credit entries and database transactions.
- Duplicate payment notifications are guarded by row locking and unique ledger references.
- Live payment collection is disabled unless explicitly enabled through server-side configuration.
- KYC and AML review records and administrator audit events are part of the backend foundation.

## Local development

### Requirements

- Python 3.12+
- Node.js 22+
- PostgreSQL 16+ (local development or a Neon development branch)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Set at least `APP_ENV=development`, a strong `SECRET_KEY` (32+ characters), and a valid PostgreSQL `DATABASE_URL`. Do not commit `.env` files.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Configure the backend API URL in the frontend environment according to `frontend/.env.example`.

## Database and Neon

Remit retains PostgreSQL and SQLAlchemy; Neon provides the managed PostgreSQL service, not a replacement ORM.

For Neon:
- Use the **pooled** Neon connection string as runtime `DATABASE_URL` for application traffic.
- Use the **direct/unpooled** Neon connection string as `DATABASE_URL_UNPOOLED` for Alembic migrations, schema inspection, backup and restore operations.
- Keep credentials in the backend hosting provider's encrypted environment-variable store. Never place a connection string in source control, issue comments or frontend `NEXT_PUBLIC_*` variables.
- Use separate Neon branches/databases for development, staging and production. Test migrations on a disposable branch before production.
- Back up and inspect an existing database before migration. Do not run the initial schema migration against a database that already contains production tables without a reviewed baseline.

Apply migrations from the backend directory:

```bash
alembic upgrade head
```

The hosted database migration is not complete until the backend host has the Neon environment variables, the existing data has been migrated and reconciled, and connection/health checks pass.

## Environment variables

| Variable | Purpose |
|---|---|
| `APP_ENV` | `development`, `testing`, `staging` or `production` |
| `SECRET_KEY` | Long random backend signing secret |
| `DATABASE_URL` | Runtime PostgreSQL URL (Neon pooled URL recommended) |
| `DATABASE_URL_UNPOOLED` | Direct PostgreSQL URL for Alembic and maintenance |
| `CORS_ORIGINS` | Explicit comma-separated frontend origins |
| `FLW_SECRET_KEY` | Flutterwave server-side secret |
| `FLW_SECRET_HASH` | Flutterwave webhook verification secret |
| `FLW_LIVE_PAYMENTS_ENABLED` | Explicit live payment safety switch; defaults to false |

Do not enable live payment collection in development, staging or production without the required provider, security, compliance and operational sign-offs.

## Security and compliance

Before operating in a country or corridor, Remit needs a documented legal entity and licensing/partner model, KYC and AML controls, sanctions/PEP screening, transaction monitoring, limits, complaints handling, privacy and retention policies, safeguarding/settlement arrangements and regulator/partner approvals as applicable.

For card payments, use provider-hosted checkout or tokenisation and maintain an appropriate PCI DSS scope. Never store full PAN or CVV. For crypto and gift cards, use approved partners and apply risk-based screening, limits, monitoring and jurisdictional restrictions.

Report suspected vulnerabilities privately to the repository owner. Do not include secrets, personal data or production records in issues.

## Quality checks

The GitHub Actions workflow runs backend lint/security checks, import checks, Alembic migration validation, PostgreSQL-backed tests and frontend build/type checks.

Run locally:

```bash
cd backend && ruff check app && bandit -r app -ll && pytest -v
cd ../frontend && npm run build
```

## Roadmap / launch gates

1. Finish secure sessions, CSRF protection, MFA and rate limiting.
2. Connect a dedicated Neon project and migrate the existing database safely.
3. Replace dashboard demo data with authenticated customer APIs.
4. Implement idempotent transfer initiation, trusted FX quotes, payout partner integration, settlement, reconciliation, refunds and reversals.
5. Add approved card, crypto and gift-card providers behind independent risk and compliance controls.
6. Complete sandbox end-to-end, concurrency, load, security, backup/restore and disaster-recovery tests.
7. Obtain legal, regulatory, provider and operational approval for each supported corridor before any live-money pilot.

See [International Corridor Strategy](docs/INTERNATIONAL_CORRIDOR_STRATEGY.md), [Enterprise Delivery Plan](docs/ENTERPRISE_DELIVERY_PLAN.md) and [Production Readiness Audit](docs/PRODUCTION_READINESS_AUDIT.md) for the detailed engineering backlog and release gates.
