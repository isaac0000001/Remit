# Remit Admin Operations & Customer Experience CRM

## Purpose

Build a secure, auditable operations workspace for customer service, transfer operations, compliance, risk and platform administration. This is an internal staff product, not a customer-facing feature. It must use the existing FastAPI service and PostgreSQL data model; it must not create a second customer or ledger source of truth.

## Product principles

1. Customer-first: every support interaction is linked to a customer and, where relevant, a transfer, payment, beneficiary or KYC case.
2. Least privilege: staff see only the fields and actions required by their role and assigned cases.
3. No silent money movement: CRM actions cannot create, settle, reverse, refund or release funds. Financial actions must use separately authorised operations APIs with idempotency, policy checks and maker-checker approval.
4. Auditable by design: every sensitive read and every mutation is attributable to a staff identity, timestamp, request ID, reason and target.
5. Privacy by design: mask personal and financial identifiers by default; do not store card data, passwords, full bank credentials or unnecessary identity-document contents in CRM notes.
6. Explainable customer outcomes: staff see a reliable timeline and clear next action, not an opaque risk score.
7. Country-aware operations: workflows and service levels must be configurable by sender/receiver corridor and local legal requirements.

## Existing foundation (verified in main)

- Admin login and administrator identity endpoint.
- Admin role checks for super-admin and compliance-admin actions.
- Customer status changes with a reason and KYC/AML/email-verification activation checks.
- KYC queue and KYC review endpoints.
- Admin audit-event rows.
- Customer, wallet, transfer, ledger, payment, beneficiary and compliance data models.
- Customer-scoped transfer history endpoints.

These are foundations, not a complete CRM. There is currently no complete customer 360 workspace, case/ticket lifecycle, staff assignment queue, communication timeline, SLA engine, customer satisfaction reporting or full operations console. Existing audit rows are not yet tamper-evident or immutable. Do not claim these capabilities are live until implemented and tested.

## Information architecture

### 1. Operations overview

Role-filtered dashboard showing:
- New and unassigned customer cases.
- Cases approaching or breaching SLA.
- Transfers pending, delayed, failed or requiring manual investigation.
- KYC cases awaiting review and cases requesting more information.
- Payment-provider incidents and webhook/reconciliation exceptions.
- Customer satisfaction and first-contact-resolution trends.
- System and corridor health, with explicit stale-data indicators.

Every metric must be derived from persisted records or an identified monitoring source. Never use demo counts in production.

### 2. Customer 360

A searchable, paginated customer directory with controlled filters: customer ID, verified email, masked phone, country, account state, KYC state and creation date. Avoid broad unbounded exports.

Customer profile tabs:
- Overview: identity basics, account state, registration date, verification status and assigned service owner.
- Activity timeline: registration, authentication/security events, KYC events, beneficiary changes, support cases, transfer state changes and outbound communications.
- Transfers and payments: references, amounts/currencies, provider references, state history and exception indicators. Never imply provider submission means payout completion.
- Wallet and ledger: balances calculated from posted ledger entries only; pending and reversed entries shown separately.
- Beneficiaries: masked account identifiers and verification status; never expose full account details to general support agents.
- KYC/compliance: restricted panel visible only to authorised compliance staff; show document metadata and review state, not unrestricted document access.
- Support: open and historical cases, notes, promised follow-ups and contact preferences.

### 3. Customer support CRM

Case types: general enquiry, transfer delay, failed transfer, payment/funding issue, beneficiary issue, KYC/document request, account access, suspected fraud/security, complaint, refund/reversal request and privacy request.

Case fields:
- Unique human-readable case reference.
- Customer and optional transfer/payment/beneficiary links.
- Category, subcategory, priority, status, channel, country/corridor.
- Assigned team and owner; created/updated timestamps.
- Customer-visible summary separated from internal notes.
- Attachments stored privately with malware scanning, access controls, retention and signed short-lived access.
- SLA policy, next response due, resolution due, breach/escalation history.
- Resolution code, customer confirmation and closure reason.

Lifecycle: new -> triaged -> assigned -> in_progress -> waiting_for_customer / waiting_for_partner -> escalated -> resolved -> closed. Reopen must retain history. Status transitions are validated; no deletion of historical cases.

Support interactions: email, in-app messages and other approved channels should be represented in one timeline with delivery state, provider reference, consent/preferences and template version. Do not send messages until an approved messaging provider and sender identity are configured.

### 4. Transfer operations workbench

Search by transfer reference, customer, provider reference and date. Show a state timeline and related payment, ledger postings, payout provider events and case history.

Exception queues:
- payment verification pending or mismatch;
- payout submitted but not confirmed;
- provider timeout or ambiguous result;
- duplicate webhook or idempotency conflict;
- reconciliation mismatch;
- transfer delayed beyond corridor-specific SLA;
- reversal/refund requested.

Operators can annotate, assign, escalate and request investigation. Financial mutations must remain outside CRM and require their own approval controls. A status must only become completed from verified payout confirmation under the payout provider contract.

### 5. Compliance and risk workspace

Separate restricted queues for KYC, sanctions/PEP/adverse-media alerts and suspicious activity cases. Capture source, match rationale, evidence reference, reviewer, decision, reason and timestamps. False-positive closure and escalation require structured reasons. Support agents must not see confidential suspicious-activity reporting or restricted investigation notes.

KYC approval must remain distinct from AML clearance and account activation. No automated risk score may make a final adverse customer decision without approved policy and human review.

### 6. Staff and access administration

Initial role matrix:
- super_admin: platform configuration and staff administration; no unilateral financial approval by default.
- operations_manager: queues, assignment, escalations and operational reporting.
- support_agent: assigned customer cases and minimum customer profile fields.
- support_lead: team queues, reassignment, QA and escalations.
- compliance_analyst: KYC and compliance cases, restricted evidence.
- compliance_manager: compliance decisions and second-level review.
- finance_operator: reconciliation and financial exception visibility; no unilateral release.
- finance_approver: separate approval permission with maker-checker controls.
- auditor: read-only access to approved audit/reporting surfaces.

Enforce permissions on the API, not just in the UI. Add MFA, session revocation, staff lifecycle management, access reviews and dual control for high-risk actions. Role changes and privilege grants must themselves be audited.

### 7. Customer experience and quality analytics

Measure:
- first response and total resolution time (median and percentile);
- SLA attainment and breach rate;
- first-contact resolution;
- reopened and repeat-contact rate;
- complaint categories and outcomes;
- transfer delay and failure rate by corridor/provider;
- customer satisfaction after case closure;
- contact volume and backlog by channel/team.

Define metric formulas, time zone, exclusions and data freshness. Do not expose small cohorts or sensitive compliance information in broad dashboards.

## Data model proposal

Introduce migration-backed entities (names illustrative; align with current naming conventions):
- support_cases
- support_case_events (append-only status/assignment/priority history)
- support_case_notes (visibility: internal or customer-visible)
- support_case_attachments (private object-storage metadata only)
- support_case_assignments
- customer_communications (provider message ID, channel, template/version, delivery state)
- service_level_policies and case_sla_events
- staff_teams and staff_team_memberships
- staff_permissions or a centrally defined permission registry
- customer_service_preferences / consent records where legally required
- audit event extensions: request_id, actor role, reason, before/after digest, source IP/device metadata subject to privacy policy.

Use foreign keys, indexes for queue filters, bounded text, UTC timestamps, retention policies and optimistic concurrency where concurrent staff edits are possible. Avoid duplicating customer PII into case records; reference customer IDs.

## API surface proposal

All endpoints require authenticated staff identity and server-side permission checks:
- GET /admin/overview
- GET /admin/customers (search, filters, cursor pagination)
- GET /admin/customers/{customer_id}/360
- GET /admin/cases and POST /admin/cases
- GET /admin/cases/{case_id}
- PATCH /admin/cases/{case_id} (validated state/priority/assignment transitions)
- POST /admin/cases/{case_id}/notes
- POST /admin/cases/{case_id}/events
- GET /admin/operations/transfers and GET /admin/operations/transfers/{transfer_id}
- GET /admin/communications and POST /admin/communications (only after provider approval)
- GET /admin/reports/customer-experience
- GET /admin/staff, POST /admin/staff, PATCH /admin/staff/{staff_id}/permissions (strictly privileged).

Use cursor pagination, filters with allowlists, rate limits, structured error responses and request IDs. Return masked fields according to role. Never accept a customer_id or staff role from the client as proof of access.

## Initial implementation status (2026-12-29)

The first support CRM backend slice is now present on the feature branch: support-case, event and note models; a migration; customer directory and Customer 360 read endpoints; case creation/list/detail/update endpoints; and role-gated notes/assignment. This is an initial backend slice only. It has not yet passed CI or been deployed. The admin frontend, MFA, SLA automation, customer communications provider, attachment handling, advanced permission registry and immutable audit infrastructure remain outstanding.

## Delivery phases and acceptance gates

### Phase A — secure foundations
- Review and tighten current admin authentication and role enforcement.
- Add MFA, staff session revocation, login throttling and staff provisioning controls.
- Create a central permission matrix and API-level tests for every role.
- Harden audit storage, append-only event history, retention and export controls.

Acceptance: unauthorised roles cannot read or mutate restricted resources; privilege changes and sensitive access are audited; security tests pass.

### Phase B — Customer 360 and directory
- Build paginated customer search and role-filtered 360 API.
- Build staff UI with masked PII and linked activity timeline.
- Derive balances from posted ledger entries only.

Acceptance: no cross-customer leakage; role-based masking verified; all data tied to real database records.

### Phase C — Support CRM
- Add cases, notes, assignments, queues, state transitions, SLA policies and event history.
- Add private attachment storage only after malware scanning and retention controls exist.
- Add communication timeline; activate outbound messaging only after provider verification.

Acceptance: complete case lifecycle, concurrency tests, assignment history, SLA tests and privacy controls.

### Phase D — Operations and compliance workbenches
- Add transfer exception queues and reconciliation views.
- Link cases to KYC, payment and transfer references.
- Add restricted compliance investigation workflows and dual-review policies.

Acceptance: CRM cannot bypass payment kill switch, ledger invariants, KYC/AML gates or payout verification.

### Phase E — analytics, QA and rollout
- Add defined customer experience metrics and operational reports.
- Add staff quality review, escalation and customer feedback.
- Run access-control, privacy, performance, backup/restore and incident-response tests.
- Pilot internally with synthetic data before any real customer use.

Acceptance: monitoring, support runbooks, escalation ownership, retention policy and production sign-off are approved.

## Release blockers and cautions

- This specification is not an implemented CRM and does not authorise launch.
- The current main branch contains only partial admin/compliance foundations described above.
- No production customer data should be loaded until database security, access controls, backups and privacy/retention rules are verified.
- Do not use real customer PII in development fixtures, screenshots, test logs or support notes.
- Do not expose suspicious activity reports or restricted compliance reasoning to customers or ordinary support staff.
- Do not let CRM status changes alter wallet balances or mark transfers paid.
- Launch the CRM in read-only/synthetic-data mode first, then enable controlled workflows after security review.


## First administrator portal implementation (December 2026)

The feature branch now includes an initial web-based operations workspace at `/admin`:

- Dedicated administrator sign-in, profile lookup and sign-out routes.
- Separate `remit_admin_session` HttpOnly cookie; the customer session cookie is not reused.
- Same-origin checks on administrator login, logout and state-changing proxy requests.
- Same-origin server proxy attaches the administrator bearer token; the browser does not read or persist the token.
- Customer directory with local filtering, role-gated Customer 360, recent transfer and support history.
- Support-case queue and basic operational counts.
- Navigation entry from the main application shell.

The interface consumes the existing admin CRM API; it does not create an alternate source of customer or ledger data. It deliberately does not provide financial controls, transfer initiation, KYC approval, customer status changes or staff provisioning. Those functions require separately designed permissions, maker-checker controls and dedicated tests.

### Current limitations and next work

- The UI is an initial internal portal, not a complete operations suite.
- Server-side permissions remain authoritative. The portal may display an access error when an administrator lacks the CRM role; hiding a link is not treated as security.
- Search filtering currently applies to the first bounded customer page returned by the API; server-side search and cursor pagination should be added before large-scale use.
- Customer 360 currently includes basic profile, transfer and support-case data. A complete activity timeline, privacy-safe communications, masked beneficiary details, ledger-derived balances and controlled document access remain future work.
- Support case creation/editing, assignment work queues, SLA timers, communications, team management, MFA and tamper-evident audit retention are not yet implemented in the portal.
- The browser session uses an HttpOnly, same-site cookie scoped to `/api`; deployment must use HTTPS. Administrator MFA, rate limiting, session revocation and security monitoring remain launch requirements.
- No live transfer, payout or payment route is enabled by this work.


## Initial administrator portal implementation

The feature branch now includes an initial Next.js `/admin` workspace and dedicated server-side administrator session routes:

- `POST /api/admin/login` exchanges credentials with the backend administrator login endpoint and stores the returned short-lived access token in a separate HttpOnly `remit_admin_session` cookie.
- `GET /api/admin/me` validates the administrator session against the backend.
- `POST /api/admin/logout` clears the administrator cookie.
- `/api/admin/[...path]` proxies authenticated requests to the backend `/admin/*` namespace, forwards the token server-side, rejects cross-origin state-changing requests, disables caching, and clears invalid sessions.
- The `/admin` page presents administrator sign-in, customer directory, customer 360 profile, support queue and operational counts.

The administrator cookie is separate from the customer `remit_session` cookie. Browser JavaScript does not receive or store the bearer token. API authorization remains authoritative; hiding UI controls is not a security boundary.

### Portal limitations and release gates

This is an initial operational portal, not a completed enterprise administration suite. Before production use, implement and test MFA, administrator login throttling and lockout, explicit staff provisioning/deactivation, role assignment and periodic access reviews, per-role field minimisation, support case creation/assignment/notes UI, SLA policies and escalation jobs, secure customer communication workflows, immutable/tamper-evident audit retention, alerting, and browser-level end-to-end tests. Do not provision new staff or expose the portal publicly until these controls are implemented and reviewed.

CI validates code quality and a clean temporary PostgreSQL migration; it does not prove that the production database exists, has been backed up, or has been migrated. The CRM remains isolated from all wallet, ledger, payment and payout mutation paths.


### Support-agent least-privilege controls

The initial support-agent access policy is enforced by backend APIs, not just the frontend:

- Support agents must search for a customer; their directory search returns a reduced identity payload and is capped at ten results.
- A support agent can open a customer profile only when they have an assigned case for that customer.
- Support agents see only cases assigned to their administrator account and only the transfer records linked to those assigned cases.
- New cases created by support agents are automatically assigned to the creating agent.
- Support agents may update case status and add customer-visible notes; changing priority, assignment, resolution metadata or creating internal notes requires a manager role.
- Attempts to read another agent's case return a not-found response to avoid disclosing case existence.

These controls are a first least-privilege baseline. They do not replace MFA, login throttling, staff lifecycle management, formal privacy review or production monitoring.
