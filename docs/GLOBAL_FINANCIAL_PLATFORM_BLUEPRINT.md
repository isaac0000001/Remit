# Remit Global Financial Platform Blueprint

**Status:** Strategic architecture baseline  
**Branch:** `strategy/global-financial-platform-blueprint`  
**Base:** `main`  
**Decision date:** 2026-12-30

## 1. Approved product direction

Remit is being developed as a global financial technology platform, not only a consumer remittance application.

The approved direction is to:

- Serve individuals, businesses, banks and financial institutions.
- Combine international remittance with a broader, modular global financial-services ecosystem.
- Embed enterprise AI intelligence across customer experience, operations, risk, compliance, finance and management.
- Provide a financial-institution-grade administration and command centre.
- Design for worldwide multi-currency and multi-rail connectivity.
- Expand corridor by corridor and product by product, subject to licensing, partner availability and operational approval.

The initial commercial focus remains senders in the United Kingdom, United States, Canada, United Arab Emirates and Europe sending to Nigeria and other approved African receiving markets. These are target corridors, not a representation that Remit is licensed or operational in every country.

## 2. Existing capabilities — reuse, do not duplicate

The current repository already contains the following foundations:

- Next.js 15 / React 19 / TypeScript customer application.
- FastAPI backend and PostgreSQL through SQLAlchemy and Alembic.
- Customer authentication and password hashing.
- Customer wallets and a double-entry ledger foundation.
- Flutterwave checkout, provider verification and webhook settlement foundations.
- KYC and compliance review foundations.
- Customer-owned beneficiary management and transfer history.
- Separate administrator authentication and role-gated administration.
- CRM support cases, notes, activity history and customer service workflows.
- CI checks for backend tests/security and frontend build/type checks.
- Existing specifications: `ADMIN_OPERATIONS_CRM_SPEC.md`, `ENTERPRISE_DELIVERY_PLAN.md`, `INTERNATIONAL_CORRIDOR_STRATEGY.md`, and `PRODUCTION_READINESS_AUDIT.md`.

These existing modules remain the source of truth. New work must extend their models, APIs, permissions, migrations and tests. Do not create a second customer directory, ledger, wallet, CRM, KYC store, or parallel transfer state system.

The merged FX correction removes hard-coded indicative exchange rates from the send-money page. Do not reintroduce estimates. A customer-facing conversion must come from a trusted, timestamped quote with an explicit expiry and disclosed fees/spread.

## 3. Target platform architecture

Keep the current modular monolith as the near-term delivery architecture. Establish clear domain boundaries and contracts so independently scaling services can be extracted later only when proven necessary. Do not introduce microservices, event brokers or distributed infrastructure merely for appearance.

### Experience channels

- Individual customer web and mobile experiences.
- Business and enterprise customer portal.
- Partner and institutional API access.
- Internal operations, compliance, finance and executive command centre.

### Core financial domains

1. **Identity and access:** customer, business and institutional identity; staff identity; strong authentication; delegated access; role and permission policies.
2. **Customer and organisation management:** extend existing customer and CRM records with organisation profiles, KYB, authorised representatives and relationship history.
3. **Ledger and accounting:** extend the existing double-entry ledger with formal chart of accounts, posting policies, immutable posted entries, reversals, suspense accounts, fee accounting, FX gain/loss, period close and reconciliation controls.
4. **Wallet and balances:** ledger-derived balances, currency-aware accounts, holds/reservations and statements. Stored-value products only after applicable permissions and safeguarding are in place.
5. **Quotes and FX:** provider-sourced rates, executable quotes, timestamps, quote expiry, spread and fee disclosure, limits, liquidity checks and persisted quote snapshots.
6. **Transfer orchestration:** idempotent commands, explicit state machine, transactional outbox, provider adapters, callback verification, status polling, exception handling and customer-visible tracking.
7. **Funding and payout rails:** adapter contracts for banks, cards, local payment systems, mobile money and approved payout partners. Each adapter must declare country, currency, limits, settlement model, status semantics and failure behaviour.
8. **Settlement and reconciliation:** provider/bank statement ingestion, matching, suspense handling, exception queues, maker-checker resolution and auditable close.
9. **Compliance and financial crime:** KYC/KYB, sanctions/PEP/adverse-media screening as applicable, transaction monitoring, case management, jurisdiction rules, limits, evidence and reporting.
10. **Customer experience and CRM:** extend the existing CRM with SLA management, secure messaging, customer communications, complaint handling, satisfaction and service analytics.
11. **Business and institutional services:** organisation onboarding, multi-user access, maker-checker approvals, bulk payouts, scheduled payments, beneficiary books, statements, APIs, webhooks and reporting.
12. **Treasury and liquidity:** currency positions, provider balances, prefunding, liquidity thresholds, funding forecasts and controlled treasury approvals.
13. **AI intelligence:** governed AI capabilities described below.
14. **Platform operations:** observability, audit, configuration, feature flags, incident management, disaster recovery and executive reporting.

## 4. Global multi-currency and multi-rail design

Use a canonical internal payment and transfer model with provider-specific adapters. Do not couple customer workflows directly to one provider's API or status vocabulary.

Every supported route must be configured with:

- Sending and receiving jurisdictions.
- Supported source and destination currencies.
- Legal entity and licensing/agent basis.
- Approved provider and contractual permissions.
- Funding and payout methods.
- Transaction limits and customer eligibility.
- Quote, fee and FX rules.
- Settlement timing and reconciliation source.
- Required KYC/AML/sanctions controls.
- Customer disclosures, complaints and refund process.
- Operational owner, monitoring and fallback policy.

Potential standards and networks (for example ISO 20022, SWIFT, SEPA, UK Faster Payments, North American and UAE domestic rails, and African instant-payment networks) are integration targets only where a licensed partner and actual technical access exist. Never imply direct network membership or availability without evidence.

Failover must be policy-driven and safe: do not resubmit an ambiguous payment to another provider until the original provider outcome is resolved or an idempotent cross-provider control proves duplicate execution cannot occur.

## 5. Enterprise AI governance

AI should assist staff and customers across the platform, but it must not become an unaccountable financial authority.

Approved use cases include:

- Customer support assistance and approved knowledge retrieval.
- Case summarisation, classification and suggested next actions.
- Compliance alert prioritisation and evidence summarisation.
- Fraud/anomaly detection and risk signals.
- Operations exception triage and reconciliation assistance.
- FX/liquidity forecasting and business intelligence.
- Personalised customer guidance within approved product rules.
- Business reporting and natural-language analytics.
- Admin content and communication drafting.

Mandatory controls:

- Human review for adverse compliance decisions, account restrictions, suspicious-activity conclusions and material customer outcomes.
- No AI authority to move funds, approve payouts, alter ledger entries, release holds, change limits or bypass maker-checker controls.
- Tool-level permissions, least privilege, tenant isolation and explicit action approvals.
- Retrieval only from authorised data; redact or minimise PII.
- Record model/version, policy, prompt/template, data provenance, tool calls and human approvals where material.
- Evaluation for accuracy, bias, prompt injection, data leakage and unsafe recommendations.
- Clear fallback to deterministic workflows when AI is unavailable or uncertain.

## 6. Financial institution-grade command centre

Extend the existing admin and CRM implementation; do not replace it.

Provide role-specific workspaces for executive oversight, operations, customer support, compliance, risk, finance, treasury, institutional relationship management, security and audit.

All dashboard metrics must be derived from authoritative records or named monitoring systems and display data freshness. Sensitive information must be permission-filtered and masked. Financial actions require separate APIs, policy checks, reason capture, idempotency and maker-checker approval. CRM and dashboard controls must never directly mutate ledger entries or bypass financial workflows.

## 7. Delivery roadmap and gates

### Stage 0 — Repository and production foundations

- Keep the merged FX correction that removes unverified rates.
- Review and close remaining open work only after its CI and security checks pass.
- Establish protected release flow, frontend/backend CI, dependency and secret scanning.
- Provision separate development, staging and production database environments.
- Inspect any existing hosted database and migration history before changing it; verify backup and restore before applying migrations.
- Replace demo customer balances, rates and transactions with authenticated API data.
- Complete secure sessions, CSRF protection, MFA, rate limiting and session revocation.

**Exit gate:** repeatable CI, safe environment separation, verified database recovery, no production demo data, reviewed access controls.

### Stage 1 — Financial core and transfer integrity

- Complete accounting policy and independent ledger review.
- Add idempotency to every money-moving command.
- Implement transfer state machine and transactional outbox.
- Implement quote persistence and trusted FX provider contracts.
- Add verified beneficiary workflow.
- Implement provider sandbox contracts, status handling, settlement, reconciliation, retries, refunds and reversals.
- Keep live execution disabled until the release gates are signed off.

**Exit gate:** concurrency, duplicate/out-of-order webhook, timeout, insufficient-funds, reversal and reconciliation tests pass.

### Stage 2 — Operations, CRM and compliance

- Complete staff lifecycle, permissions, MFA and access reviews.
- Add maker-checker and step-up authentication for sensitive actions.
- Complete case SLA, escalation, secure messaging and complaint workflows.
- Add sanctions/PEP screening and transaction monitoring integrations through approved providers.
- Make audit retention tamper-evident and independently reviewable.
- Add operational dashboards and exception queues.

**Exit gate:** end-to-end staff workflows, independent security review, compliance owner sign-off and audited operating procedures.

### Stage 3 — Initial approved corridors

- Prioritise UK, USA, Canada, UAE and selected European sending markets into Nigeria.
- Select receiving countries and providers individually.
- Complete country-specific legal, regulatory, safeguarding, data, tax and consumer-disclosure assessments.
- Run provider sandbox and controlled pilot tests before each corridor.
- Monitor service levels, settlement, fraud, complaints and reconciliation.

**Exit gate:** corridor-specific approvals and partner contracts; signed operational, finance, compliance and security readiness.

### Stage 4 — Business and institutional platform

- Add KYB and organisation hierarchy.
- Add multi-user permissions and delegated administration.
- Add bulk and scheduled payments, approval workflows and business statements.
- Add partner API credentials, scopes, rate limits, webhooks and sandbox.
- Add institutional onboarding, support and reporting.

**Exit gate:** tenant isolation, KYB, API security, approval controls, reconciliation and enterprise support verified.

### Stage 5 — Global financial services ecosystem

- Add additional funding, payout and settlement rails through approved adapters.
- Add multi-currency wallet products only with required permissions and safeguarding.
- Add treasury and liquidity management.
- Add approved adjacent financial products only after separate product, legal, risk and operational review.
- Expand to new countries using repeatable corridor certification.

**Exit gate:** each product and jurisdiction independently approved; no blanket global enablement.

### Stage 6 — Governed enterprise AI and optimisation

- Roll out AI case assistance and operational intelligence first.
- Add fraud and anomaly models with human review and measured performance.
- Add forecasting, analytics and customer assistance.
- Establish AI model inventory, evaluations, monitoring, incident response and rollback.

**Exit gate:** documented model risk approval, privacy/security review, measurable quality and safe deterministic fallback.

## 8. Non-negotiable financial and security invariants

- No real customer funds until the required licences, partner contracts, safeguarding arrangements and operational approvals exist.
- No production database reset, blind baseline migration or unverified schema change.
- No hard-coded or fabricated live FX rate.
- No raw card credentials stored by Remit; use provider-hosted or tokenised collection.
- No payout to an unverified beneficiary.
- No transfer marked complete without provider-confirmed payout evidence.
- No posted ledger entry edited or deleted; correct errors through authorised reversals.
- No duplicate posting or payment execution under retries.
- No AI-only adverse customer decision or AI-authorised money movement.
- No cross-tenant access or unmasked sensitive information for unauthorised staff.
- No silent provider failover where the original outcome is ambiguous.
- No production release without tested rollback, monitoring, backup and recovery procedures.

## 9. Measurable operating standards

Define and report service-level objectives for availability, API latency, quote freshness, transfer completion, payout confirmation, settlement reconciliation, fraud loss, false positives, support response/resolution, recovery time and recovery point. Targets must be agreed from partner capabilities and risk appetite; do not publish aspirational figures as achieved performance.

## 10. Repository implementation rule

Before every feature:

1. Inspect current models, migrations, services, routes, frontend pages, tests and open pull requests.
2. Reuse existing domain objects and APIs where they are authoritative.
3. Write a short design and migration plan for changes to financial data.
4. Implement on a dedicated feature branch.
5. Add permission, audit, idempotency and failure-path tests as appropriate.
6. Run backend and frontend checks and review the diff.
7. Open a pull request; do not bypass required review or merge/deploy unverified changes.

This blueprint is the approved global product direction. Existing detailed specifications remain authoritative for their respective domains unless explicitly revised through a reviewed change.
