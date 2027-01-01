# Remit Global Revolution Programme

## Vision

Remit is being built as a global financial operating system connecting individuals, businesses, merchants, banks and financial institutions through one secure, multi-currency financial infrastructure.

The platform must not become a collection of disconnected products. Each product uses shared identity, ledger, compliance, risk, FX, payment orchestration, reconciliation, notification and audit capabilities, while preserving separate financial accounts and legal/operational boundaries.

## Product portfolio

### 1. Remit Personal
- Multi-currency wallet and global account capabilities where supported.
- Internal Remit-to-Remit transfers.
- International bank and mobile-money remittances.
- Payment requests, QR payments and scheduled transfers.
- Statements, transaction search and financial insights.
- Virtual and physical cards through approved issuers.

### 2. Remit Business
- Business accounts and separate merchant settlement balances.
- Supplier, employee and bulk payouts.
- Payroll and contractor payments.
- Invoicing, payment links and recurring collections.
- Team roles, approval policies and multi-user business access.
- Treasury views, reconciliation and downloadable reports.

### 3. Remit Pay
- Hosted checkout and payment links.
- Merchant API keys, SDKs and signed webhooks.
- Payment status verification and idempotent collection.
- Refund workflows and merchant settlement.
- Reconciliation, dispute evidence and payout reporting.

Merchant collections must never automatically credit an owner's personal wallet. Any later movement from merchant funds to a personal account must be an explicit, policy-controlled, audited transfer from an eligible settled balance.

### 4. Remit Global Account and FX
- Multi-currency balances and account statements.
- Local receiving details through approved banking partners.
- Firm FX quotes with expiry, disclosed fees and rate.
- Rate alerts and scheduled conversion.
- Liquidity-aware routing and treasury controls.

### 5. Remit SmartRoute
Compare only approved, available payment routes using total customer cost, expected delivery time, success rate, corridor coverage, provider health, liquidity and compliance constraints. Show the customer the selected route and material fees before confirmation. Never promise a route or delivery time that is not supported by live provider data.

### 6. Remit Shield
- Account takeover and device-risk signals.
- Transaction velocity and anomaly detection.
- Beneficiary and mule-account risk signals.
- Sanctions/AML screening integrations.
- Case management, explainable risk decisions and human review.
- Strong authentication for sensitive actions.

AI may prioritise and explain risk but must not independently override compliance restrictions or approve prohibited transactions.

### 7. Remit AI
A financial assistant for account questions, spending explanations, transfer preparation, fee comparisons and business reporting. Financial actions require explicit customer confirmation, policy checks and auditable execution. AI must not receive unrestricted authority to move money, change account ownership or bypass approval controls.

### 8. Remit Digital
- Approved gift-card and voucher redemption partnerships.
- Stablecoin and crypto services only through authorised providers and supported jurisdictions.
- Wallet/network validation, blockchain monitoring, sanctions screening and confirmation thresholds.
- Clear separation between digital-asset custody, fiat balances and merchant settlement.

### 9. Remit Institutional and Connect
- Partner APIs for banks, fintechs and payment institutions.
- Payout, collection, FX, reconciliation and reporting APIs.
- Institutional access controls, tenant isolation, service credentials and audit.
- Contractual limits, partner onboarding and regulated activity boundaries.

## Shared platform foundation

1. Identity, authentication, customer and business profiles.
2. Double-entry, multi-currency ledger with immutable posted entries.
3. Wallets, holds, available-balance calculation and reconciliation.
4. Payment orchestration and provider adapters.
5. FX quote, pricing and liquidity services.
6. KYC, KYB, AML, sanctions and transaction monitoring.
7. Risk engine, fraud cases and operational review.
8. Idempotency, event outbox, retries and webhook delivery.
9. Notifications, statements, support and dispute workflows.
10. Enterprise admin command centre with maker-checker and tamper-evident audit.
11. Observability, incident response, backups and disaster recovery.
12. Developer portal, API credentials, sandbox and integration documentation.

## Delivery sequence

### Phase A — Core customer money movement
- Complete internal same-currency customer transfers.
- Complete customer wallet funding and verified deposit settlement.
- Complete external remittance lifecycle and payout confirmation.
- Add customer transaction history, receipts and notifications.
- Add limits, holds, fraud checks, dispute and reconciliation controls.

### Phase B — Merchant and business operations
- Complete merchant checkout verification.
- Add merchant ledger accounts and settlement postings.
- Add fees, refunds, disputes and payout workflows.
- Add business membership, roles and maker-checker approvals.
- Add bulk payout, invoices and payroll foundations.

### Phase C — Global account and routing
- Add multi-currency account capabilities through approved partners.
- Add live FX quote and pricing services.
- Build SmartRoute with provider health, cost and liquidity-aware selection.
- Expand supported corridors only after provider, legal and operational readiness.

### Phase D — Cards and digital products
- Integrate card issuer/processor partners.
- Add approved gift-card and voucher services.
- Assess crypto/stablecoin services by country, licence, custody and compliance readiness.

### Phase E — Institutional ecosystem
- Expand partner APIs and institutional onboarding.
- Add tenant isolation, service accounts, partner settlement and reporting.
- Develop liquidity, treasury and institutional reconciliation capabilities.

## Non-negotiable financial controls

- No balance changes outside balanced ledger postings.
- No customer-to-customer transfer without sender authentication, ownership checks, available balance checks, limits, idempotency and atomic posting.
- No merchant collection credit to personal wallets.
- No provider callback treated as proof of payment without server-side provider verification.
- No duplicate posting on webhook retries or API retries.
- No silent FX conversion; disclose and obtain acceptance of a firm quote.
- No production financial capability enabled solely because code has merged.
- Test and live environments, credentials, balances and provider accounts must remain isolated.
- Production launch requires regulatory and partner approvals, production database and reviewed migrations, reconciliation, security testing, operational runbooks and incident response.

## Initial market sequencing

Start with the established UK, USA, Canada, UAE and European sending markets and Nigeria/African receiving markets, then expand corridor-by-corridor. Country availability must be determined by actual licences, partner coverage, payout rails, sanctions rules, currency support and operational readiness.

## Success measures

Measure customer outcomes rather than feature count:
- Total cost to send and receive.
- Quote-to-delivery time and payout success rate.
- Payment failure and refund rates.
- Reconciliation breaks and time to resolution.
- Fraud loss and false-positive rates.
- Customer support resolution time.
- Merchant settlement timeliness.
- API uptime, latency and webhook delivery.
- Customer retention and active multi-product usage.

## Current implementation boundary

This roadmap is a product and architecture direction. It does not mean every listed service is built, licensed, integrated or live. Existing provider payment flags remain disabled until the required production gates are met.