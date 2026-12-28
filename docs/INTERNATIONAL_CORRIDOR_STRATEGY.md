# Remit International Corridor Strategy

**Product direction:** international senders in the United Kingdom, United States, Canada, United Arab Emirates and Europe sending funds to Nigeria and other African receiving markets.

**Important status:** these are target markets, not a declaration that Remit is licensed, live, or currently able to serve every corridor. Every country/currency/payment-method combination must remain disabled until provider coverage, legal permissions, compliance controls, treasury and operational readiness are approved.

## 1. Sender-market framework

| Sender market | Primary settlement currency | Initial product priority |
|---|---:|---|
| United Kingdom | GBP | Bank transfer and provider-hosted card funding |
| United States | USD | Bank transfer and provider-hosted card funding |
| Canada | CAD | Bank transfer and provider-hosted card funding |
| United Arab Emirates | AED | Bank transfer and provider-hosted card funding |
| Euro-area countries | EUR | Bank transfer and provider-hosted card funding |
| Other European countries | Local currency, subject to provider support | Add country by country; do not assume EUR coverage |

The European market must be represented as individual countries, not one undifferentiated jurisdiction. Non-euro countries may have different currencies, licensing rules, consumer disclosures and provider coverage.

## 2. Receiving-market rollout

### Wave 1 — Nigeria
- Receiving currency: NGN.
- Payout methods: bank account first; mobile money or cash pickup only where a contracted, authorised provider supports the exact market and method.
- Required controls: beneficiary validation, account-name checks where available, payout status confirmation, settlement reconciliation and exception handling.

### Wave 2 — Selected African markets
Evaluate Ghana (GHS), Kenya (KES), Uganda (UGX), Tanzania (TZS), Rwanda (RWF), Senegal (XOF), Côte d’Ivoire (XOF) and South Africa (ZAR) as candidate markets. These are evaluation candidates, not enabled corridors. Each requires a country-specific legal and provider assessment before activation.

## 3. Corridor is a country-pair, not a continent flag

A corridor record must identify at least:
- Sender country and ISO 3166-1 alpha-2 code.
- Sender currency and ISO 4217 code.
- Receiver country and ISO 3166-1 alpha-2 code.
- Receiver currency and ISO 4217 code.
- Funding methods and payout methods independently.
- Contracted provider and provider product/route identifier.
- Applicable legal entity, licence/agent basis and permitted customer type.
- KYC/AML/sanctions requirements, transaction limits and required disclosures.
- FX quote source, fee schedule, quote expiry and settlement/reconciliation rules.
- Operational owner, support hours, incident escalation and effective dates.

Do not infer that a route is available because both countries are supported separately by a provider. Obtain written confirmation for the exact sender country, receiver country, currency, funding method, payout method, customer type and settlement model.

## 4. Corridor lifecycle

Use explicit states:
1. `evaluation` — commercial and legal due diligence only.
2. `configured` — provider and compliance configuration prepared, still unavailable to customers.
3. `sandbox` — test credentials and synthetic transactions only.
4. `approved` — written legal/compliance, treasury, operations and engineering sign-off recorded.
5. `live` — enabled for the approved customer segment and limits.
6. `suspended` — new transfers blocked; in-flight transactions reconciled and handled under incident procedures.
7. `retired` — no new transfers; historical records retained according to policy.

Default state for every new corridor is `evaluation`. Production code must fail closed for any state other than `live`.

## 5. Currency and FX rules

- Store money as integer minor units (or a rigorously specified decimal type); never use binary floating point for financial amounts.
- Store the ISO currency code with every amount and ledger posting.
- Do not assume all currencies have two decimal places; use a maintained ISO 4217 exponent table.
- Persist the exact FX quote, quote source, timestamp, expiry, markup/spread, fees, sender debit and recipient payout amounts against each transfer.
- Show fees, exchange rate, recipient amount, delivery estimate and quote expiry before customer confirmation.
- Never present a static or stale rate as a live executable quote.

## 6. Provider architecture

Keep funding, FX and payout providers behind separate adapter interfaces. A provider that accepts a card does not automatically provide a licensed remittance service or a payout network. A payout aggregator does not automatically provide sender-side collection, FX, safeguarding or regulatory permissions.

Provider due diligence must verify:
- Exact corridor and method coverage, local entity and regulatory permissions.
- Contracting entity, permitted business model, sub-agent restrictions and geography.
- Settlement currencies, prefunding/collateral, cut-off times and liquidity requirements.
- API/webhook authentication, idempotency, status semantics, reversals and reconciliation files.
- Pricing, minimums, reserves, chargebacks, refunds, service levels and termination rights.
- Data residency, subprocessors, security attestations and incident notification.

## 7. Release gates

A corridor must not become live until all are complete:
- Legal/compliance confirms Remit's entity, licence or authorised partner model for both sides of the route.
- KYC, sanctions/PEP screening, transaction monitoring, limits and escalation are operational.
- Provider contract and exact route are approved.
- Treasury confirms prefunding, FX exposure and settlement controls.
- End-to-end sandbox tests cover success, pending, rejection, duplicate/out-of-order callbacks, timeouts, reversals and reconciliation.
- Customer disclosures, complaints handling, receipts, privacy notices and support procedures are ready.
- Production monitoring, alerting, incident ownership and rollback/suspension controls are tested.

## 8. Initial delivery order

1. Build the corridor data model and administrative approval workflow, with all routes disabled by default.
2. Complete Nigeria receiving route with a contracted payout partner and verified beneficiary workflow.
3. Validate sender-side collection for UK, US, Canada, UAE and each approved European country separately.
4. Add FX quote and fee transparency with persisted quote snapshots.
5. Add additional African destinations only after repeating the full country-specific approval process.

**Current implementation boundary:** the repository has payment and ledger foundations, but this strategy document does not represent live payout integrations, corridor licensing, provider contracts, or production approval. Live money movement must remain disabled until the release gates are satisfied.
