# Remit funding methods and merchant API specification

**Status:** product and engineering specification; not evidence that any new funding method is integrated, contracted, licensed, or live.

## 1. Product objective

Provide customers with a unified way to add value to an eligible Remit wallet and provide approved businesses with secure APIs to accept payments on their e-commerce sites. Support a broad funding-method catalogue, including conventional rails, crypto and gift-card redemption, without weakening ledger integrity or confusing wallet deposits with merchant checkout payments.

The existing customer, wallet, payment, provider-verification, webhook-settlement and double-entry ledger foundations remain authoritative. Extend those systems; do not create a second wallet, payment ledger, customer identity store or parallel settlement truth.

## 2. Funding-method catalogue

Funding methods are represented as provider-backed, country- and currency-specific capabilities. Each method has an explicit lifecycle: `evaluation`, `configured`, `sandbox`, `approved`, `live`, `suspended` or `retired`. Default is `evaluation`; production must fail closed unless a route is explicitly `live`.

| Method | Customer experience | Evidence required before credit | Key constraints |
|---|---|---|---|
| Bank transfer / local bank rails | Display provider-issued account or transfer instructions and a unique reference | Authenticated bank/provider notification plus settlement/reconciliation match | Country, currency, account ownership, cut-offs, reversals and reference matching |
| Cards | Provider-hosted checkout or tokenised collection | Server-side provider verification and authenticated webhook; never trust browser redirect | PCI scope, 3DS/SCA where applicable, chargebacks, refunds and card-country rules |
| Open banking / account-to-account | Customer authorises a bank payment | Provider-confirmed payment and settlement state | Bank coverage, consent, Strong Customer Authentication and revoked/expired authorisations |
| Mobile money | Provider-hosted or approved mobile-money flow | Provider verification and reconciled transaction ID | Operator/country availability, wallet ownership, limits and reversals |
| International bank transfer | Provider or partner transfer instructions | Confirmed receipt and matched bank statement/provider event | SWIFT/local partner access, correspondent fees, FX, settlement delays and compliance |
| Cash / agent / voucher networks | Unique deposit reference or voucher issued by an approved partner | Partner-confirmed redemption and settlement | Agent licensing, cash controls, AML, geography and reconciliation |
| Crypto assets and stablecoins | Deposit through an approved custody/on-ramp partner or a controlled address flow | Correct chain/asset/address, required confirmations, risk screening and partner settlement confirmation | Asset/chain allowlist, custody, sanctions exposure, Travel Rule where applicable, volatility, fees and legal permissions |
| Gift cards and digital vouchers | Redeem eligible card/voucher through an authorised redemption partner | Partner verifies issuer, balance, ownership/fraud checks and irrevocable redemption/settlement | Issuer and country allowlist, resale restrictions, fraud/chargeback risk, fees and redemption terms |
| Approved merchant/business balance | Eligible business receives settlement or internal transfer | Reconciled underlying payment and permitted ledger transfer | KYB, tenant permissions, settlement policy, holds and no circular/unbacked credits |

The catalogue is extensible. Additional methods may include payroll disbursement, refunds to wallet, partner cash-in, regional instant-payment schemes and other regulated payment products when a real provider supports them.

### 2.1 Crypto-specific controls

- Do not treat “crypto” as one universally supported method. Approve each asset, chain, network, country, customer type and provider combination independently.
- Start with a custody/on-ramp partner that can supply authenticated deposit events, screening, settlement and reconciliation. Do not invent deposit addresses or claim direct network access.
- Bind every deposit instruction to a unique customer/deposit reference and expected asset/network. Warn customers that sending on a different network or unsupported asset may result in loss.
- Confirm chain finality using provider-defined confirmation policy; detect reorgs, replaced transactions, underpayments, overpayments, duplicate transaction hashes and late deposits.
- Screen addresses and transactions for sanctions, illicit exposure and other financial-crime risk using an approved provider. Apply applicable Travel Rule, recordkeeping and reporting requirements.
- Define conversion, spread, network fee, valuation timestamp and settlement currency before customer confirmation. Do not expose an indicative crypto value as a guaranteed wallet credit.
- Credit only after the approved partner confirms the required state and the conversion/settlement amount is final. Use idempotent posting keyed by provider event and chain transaction identity.
- Keep crypto funding disabled until legal/regulatory review, partner due diligence, custody model, AML controls, operational recovery and accounting treatment are approved.

### 2.2 Gift-card-specific controls

- Gift cards are not cash-equivalent by default. Support only named issuers, products, denominations, countries and redemption channels approved by a contracted partner.
- Do not accept card numbers/PINs through ordinary support chat, email, logs or untrusted browser analytics. Use a partner-hosted secure redemption interface or a tightly controlled server-side token exchange.
- Never credit a wallet based on a photograph, screenshot, user-entered balance, receipt or unverified code.
- Require partner confirmation of validity, remaining balance, issuer, currency, fraud/chargeback status and completed redemption. Record partner transaction identifiers and settlement evidence.
- Apply fraud controls for stolen, already-redeemed, resold, region-locked, expired, altered or suspicious cards. Apply velocity and value limits and manual review where required.
- Show the conversion rate, fees, final wallet amount, restrictions and irreversibility before redemption. Define how failed, partial and reversed redemptions are handled.
- Do not enable gift-card deposits until legal counsel and compliance approve the business model and a reputable authorised redemption partner is contracted.

## 3. Shared funding lifecycle

Use a canonical funding-intent lifecycle, adapted to the provider's actual state vocabulary:

1. `created` — request validated; no money received.
2. `awaiting_customer_action` — checkout, transfer instruction or redemption action issued.
3. `pending_provider` — provider has accepted but has not confirmed final settlement.
4. `under_review` — compliance, fraud or reconciliation hold; no spendable credit.
5. `settled` — provider evidence and reconciliation requirements satisfied.
6. `credited` — balanced ledger posting committed once.
7. `failed`, `expired`, `cancelled`, `reversed` or `refunded` — terminal or controlled exception states with reason and evidence.

A funding intent is not a wallet balance. A pending, under-review or unconfirmed payment must not increase spendable balance. If a provider reports a reversal after credit, post a controlled compensating ledger transaction; never edit or delete a posted entry.

Every command must be idempotent. Verify provider signatures and independently retrieve/verify transaction details where supported. Match amount, currency, customer, reference, provider account and expected method. Persist provider event IDs and enforce uniqueness. Handle duplicate, delayed and out-of-order webhooks, timeouts, retries and reconciliation mismatches.

## 4. Wallet funding versus merchant checkout

These are separate products sharing the existing payment adapters and authoritative ledger:

- **Wallet funding:** verified incoming funds are settled and then credited to the customer's own currency-specific wallet, subject to holds and eligibility.
- **Merchant checkout:** a customer pays a business for an order. Record the merchant payment and merchant settlement liability; do not credit the buyer's wallet or silently treat merchant proceeds as customer deposits.
- **Merchant settlement:** transfer funds to a verified merchant settlement destination under approved reserves, fees, refunds, chargebacks, KYB and payout controls.

Do not allow merchant API keys to directly write ledger entries, bypass compliance, or issue arbitrary wallet credits.

## 5. Merchant API and e-commerce credentials

Merchant onboarding requires KYB, beneficial-owner and representative checks as applicable, business approval, permitted product/country/currency configuration and settlement-destination verification.

Issue separate credentials per merchant and environment:
- Public identifier, e.g. `pk_test_` / `pk_live_`, for permitted client-side identification only.
- Secret credential, e.g. `sk_test_` / `sk_live_`, for server-to-server authentication only.
- Independent webhook signing secret per endpoint.
- Sandbox and live credentials must be isolated and must never cross-credit environments.

Credential controls:
- Generate high-entropy random secrets once; show the full secret only at creation.
- Store only a cryptographic digest of the secret, with a public key identifier and metadata. Compare securely.
- Support scopes, merchant ownership, creation/expiry, rotation, immediate revocation, last-used time, audit trail and optional IP allowlists.
- Apply per-merchant and per-key rate limits, request-size limits, abuse detection and idempotency.
- Never expose secret credentials in frontend bundles, mobile apps, logs, analytics, support tickets or source control.
- Use separate staff permissions and maker-checker approval for live credential creation and high-risk actions.

### 5.1 Core API flow

1. Merchant backend creates a payment intent with amount in integer minor units, ISO currency, order reference, customer reference (minimised), allowed payment methods, return URL and an `Idempotency-Key`.
2. Remit validates merchant status, scope, currency/method availability, amount limits, origin/URL policy and idempotency.
3. Remit returns a payment-intent ID and hosted checkout URL. The merchant redirects the buyer to the hosted checkout.
4. Provider processes payment. Remit verifies provider callback/webhook and authoritative transaction details.
5. Remit updates payment state and ledger/merchant liability transactionally and idempotently.
6. Remit sends a signed merchant webhook and exposes an authenticated status endpoint. Merchant must verify webhook signature and timestamp, deduplicate event ID, and query status if uncertain.
7. Refunds and settlements use separate permissions, state machines, approval controls and reconciliation.

Illustrative endpoint families (final paths and schemas must align with existing routers and versioning):
- `POST /v1/merchant/payment-intents`
- `GET /v1/merchant/payment-intents/{id}`
- `POST /v1/merchant/refunds` (separate approval/scope)
- `GET /v1/merchant/events`
- `POST /v1/merchant/webhook-endpoints`
- `POST /v1/merchant/api-keys` and controlled rotate/revoke operations

Do not expose a live endpoint until its implementation, permissions, schema, tests and provider path are complete.

### 5.2 Webhook contract

Webhook events should have a stable event ID, event type, creation timestamp, API version, merchant ID, object ID and minimal payload. Sign the exact raw body with a per-endpoint secret and include timestamp/signature headers. Enforce a bounded timestamp tolerance and constant-time signature comparison. Provide retries with exponential backoff, delivery records, manual replay with audit, endpoint disablement and event deduplication. Do not include secrets, full payment credentials or unnecessary personal data.

Initial event types may include `payment.pending`, `payment.succeeded`, `payment.failed`, `payment.expired`, `refund.pending`, `refund.succeeded` and `settlement.paid`. Publish only events that reflect authoritative state transitions.

## 6. Merchant integration experience

Provide versioned API documentation, SDKs and examples for server-side integrations, plus a hosted checkout that minimises PCI scope. Prioritise:
- Custom websites using REST APIs.
- WooCommerce and Shopify integrations only after platform policy and app-review requirements are met.
- Magento and other commerce platforms after demand and partner readiness.
- Mobile and enterprise integrations using the same server-side security model.

Provide test keys, deterministic sandbox outcomes, sample webhook events, test cards/payment fixtures from the provider where authorised, API explorer, integration health and clear error codes. Sandbox balances and events must be synthetic and physically separated from production ledgers and provider credentials.

## 7. Data and architecture principles

Reuse existing customer identity, KYC, wallet, payment, ledger, provider verification and webhook foundations. Before coding, inspect existing models, migrations, router registration, service boundaries and tests.

Likely additions (subject to schema audit) include merchant organisation and member permissions, merchant API credential metadata/digests, payment intents, webhook endpoints/delivery attempts, funding-method configuration and funding-intent records. Do not duplicate the existing `Payment` table or wallet/ledger records. Prefer extending existing payment records with a typed ownership/purpose relationship only after a reviewed data model proves that is safe.

All amounts use integer minor units or a rigorously specified decimal type and explicit ISO currency. Provider raw payloads must be minimised, encrypted or access-restricted as appropriate, and retained only under policy. Financial state transitions must be auditable.

## 8. Release and operational gates

Before any funding method or merchant live mode is enabled:
- Contract, provider capabilities, exact country/currency/method support and settlement model are verified.
- Legal, licensing, consumer protection, data, tax and regulatory review is complete for the actual business model and jurisdiction.
- KYC/KYB, sanctions/PEP screening, transaction monitoring, fraud controls, limits and escalation are operational.
- Provider sandbox tests cover success, pending, decline, duplicates, out-of-order events, timeout, partial settlement, reversal and reconciliation.
- Ledger concurrency, idempotency, accounting, refunds, chargebacks, reserves and reconciliation receive independent review.
- Secrets, webhook signatures, tenant isolation, authorisation, rate limits and abuse controls pass security tests.
- Customer disclosures, fees, FX, redemption restrictions, complaints and support processes are ready.
- Production database, migrations, backup/restore, monitoring, incident response and rollback are verified.

Keep `FLW_LIVE_PAYMENTS_ENABLED` disabled and keep all new methods disabled until their individual gates pass. A successful build or a provider sandbox test is not production approval.

## 9. Delivery order

1. Audit current payment and ledger models and finish the existing provider-backed card funding path in sandbox.
2. Specify and implement the canonical funding-intent state model and reconciliation controls, reusing existing payment settlement.
3. Add approved bank-transfer/open-banking/mobile-money adapters according to provider coverage.
4. Build merchant/KYB and API credential foundations, then payment intents and signed webhooks in sandbox.
5. Add crypto through an approved custody/on-ramp partner after jurisdiction and compliance review.
6. Add gift-card redemption only through an authorised partner after fraud and legal review.
7. Add commerce plugins, settlement/refunds and production certification.
8. Enable methods individually by country, currency, customer segment and provider after signed release approval.

**Current status:** this document is a specification only. It does not add API endpoints, provision partners, create database tables, enable crypto or gift-card deposits, or activate live payment collection.
