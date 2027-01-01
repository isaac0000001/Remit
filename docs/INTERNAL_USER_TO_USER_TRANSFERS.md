# Remit Internal User-to-User Transfers

## Product requirement
Verified, eligible Remit customers must be able to send funds directly to other Remit customers. This is an internal wallet transfer, separate from external remittance, merchant checkout collection, merchant settlement, card funding, and bank deposits.

## Customer experience
- Find a recipient by Remit ID or username; phone/email lookup may be offered only where the recipient has verified that identifier and privacy settings permit discovery.
- Show a confirmation screen with the recipient's verified display name, masked identifier, source wallet/currency, amount, fee, total debit, and recipient amount.
- Require explicit final confirmation before posting.
- Show a receipt and transaction reference after success.
- Provide searchable sent/received history and status details.
- Do not reveal whether an arbitrary phone number or email belongs to a Remit customer when privacy rules prohibit discovery.

## Initial release scope
- Support transfers between active, fully eligible Remit customers.
- First release: same-currency wallet-to-wallet transfers only. Do not silently convert currencies.
- Sender must own the source wallet; recipient must own the destination wallet.
- Both wallets must be active and in the same currency.
- Sender must have sufficient available balance after applicable holds.
- Enforce per-transaction, daily, monthly, velocity, account-tier and jurisdiction limits from centrally managed policy.
- Apply a fee only when the current fee schedule says one applies. Show the fee before confirmation.
- Support an optional transfer note with length and content controls.
- Require idempotency keys to prevent duplicate sends on retries.
- Block self-transfers unless a future explicit product rule permits them.
- Apply risk controls for unusual velocity, sanctions/AML alerts, account restrictions and suspicious recipient patterns.

## Atomic ledger design
A transfer must be one atomic, balanced ledger transaction. For a same-currency transfer of amount A and fee F:
- Debit sender wallet by A + F when the fee is charged to sender.
- Credit recipient wallet by A.
- Credit the configured fee-revenue account by F.
- If F is zero, debit sender by A and credit recipient by A.

The exact fee-account mapping and accounting treatment must be approved by Finance/Compliance before production. All entries must be in the same currency and sum to equal debits and credits. Never update wallet balances directly; derive balances from posted ledger entries.

Lock sender and recipient wallet/ledger accounts in a deterministic order inside one database transaction. Recheck ownership, wallet status, holds, limits and available balance while locks are held. Commit both sides together or neither side. Use a unique transfer reference and idempotency constraint scoped to the authenticated sender.

## API and security
Suggested authenticated customer API:
- POST /api/v1/transfers/internal — create and post an internal transfer.
- GET /api/v1/transfers/internal — list the authenticated customer's sent and received transfers.
- GET /api/v1/transfers/internal/{transfer_id} — read a transfer only if the customer is sender or recipient.
- GET /api/v1/recipients/resolve — resolve an allowed recipient identifier with privacy-safe responses.

Use the existing customer authentication and wallet/ledger services. Never accept sender customer ID or sender wallet ownership from request data; derive the sender from the authenticated principal. Resolve and validate the recipient server-side. Do not expose another customer's private profile or wallet identifiers.

Require request validation, scoped rate limits, idempotency, audit events for risk decisions and administrative interventions, and generic responses that do not enable account enumeration. Do not log credentials, full phone numbers, or sensitive payment data.

## Transaction states and notifications
For the first same-currency internal release, a successful ledger post is final and atomic. Maintain a clear status model for initiated, pending review, posted, rejected and reversed where operationally necessary. A pending/review state must not debit or credit spendable balances until posting is authorised. Notify sender and recipient only after commit; notification failure must not roll back a posted transfer. Use an outbox/retry pattern to avoid losing notifications.

## Reversals, disputes and support
Never delete or edit posted ledger entries. A mistaken or fraudulent transfer must be handled through a separately authorised compensating ledger transaction with reason, actor, linked original reference and audit trail. Support staff must not directly alter balances. Define customer dispute, recovery and mistaken-recipient policies before launch; do not promise unconditional reversals after a recipient has received funds.

## Cross-currency future phase
Cross-currency transfers between Remit users are a later phase. They require a firm FX quote with expiry, disclosed rate and fees, explicit acceptance, treasury/liquidity controls, and balanced accounting across currency-specific accounts. Do not implement implicit conversion in the same-currency release.

## Acceptance tests
- Active customer can send to another eligible customer with a matching same-currency wallet.
- Recipient gets the exact intended amount and sender is debited once.
- Insufficient balance, inactive/restricted customer, inactive wallet, unsupported currency, self-transfer and limit breach are rejected.
- Concurrent attempts cannot overspend the sender wallet.
- Duplicate idempotency key returns the original result for the same request and rejects a different request.
- Sender and recipient history is correctly scoped; unrelated customers cannot read the transfer.
- Failure at any stage leaves no one-sided ledger posting.
- Ledger debit and credit totals balance for every posted transfer.
- Fee-free and fee-bearing cases are tested.
- Notification retry cannot duplicate or reverse a financial posting.
- Reversal uses a new compensating transaction and preserves the original record.

## Release gates
This feature must remain unavailable for real-money use until production database provisioning, reviewed migrations, ledger concurrency and reconciliation tests, customer authentication hardening, transaction limits, AML/fraud controls, customer disclosures, operational monitoring, dispute processes and applicable regulatory approvals are complete. Test-mode balances must never affect live balances.