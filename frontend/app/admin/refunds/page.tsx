"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowLeft, CheckCircle2, RefreshCw, ShieldCheck } from "lucide-react";

type Admin = { id: string; email: string; role: string };
type Refund = {
  refund_id: string;
  refund_ref: string;
  merchant_id: string;
  merchant_name: string;
  checkout_id: string;
  checkout_reference: string;
  amount: string;
  currency: string;
  reason: string;
  status: string;
  reviewed_by_admin_id?: string | null;
  reviewed_at?: string | null;
  review_reason?: string | null;
  authorized_by_admin_id?: string | null;
  authorized_at?: string | null;
  created_at: string;
};

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api/admin/${path}`, {
    ...options,
    credentials: "same-origin",
    cache: "no-store",
    headers: {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(typeof payload?.detail === "string" ? payload.detail : "The request could not be completed.");
  }
  return payload as T;
}

export default function AdminMerchantRefundsPage() {
  const [admin, setAdmin] = useState<Admin | null>(null);
  const [refunds, setRefunds] = useState<Refund[]>([]);
  const [filter, setFilter] = useState("requested");
  const [reasons, setReasons] = useState<Record<string, string>>({});
  const [busyId, setBusyId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const suffix = filter ? `?status_filter=${encodeURIComponent(filter)}&limit=100` : "?limit=100";
      setRefunds(await request<Refund[]>(`merchant-refunds${suffix}`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load refund queue.");
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => {
    let active = true;
    request<Admin>("me")
      .then((profile) => { if (active) setAdmin(profile); })
      .catch(() => { if (active) setError("Administrator sign-in is required. Sign in through the operations centre first."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (admin && ["super_admin", "finance_admin"].includes(admin.role)) void load();
  }, [admin, load]);

  async function act(refund: Refund, action: "review" | "authorize", decision?: "approve" | "reject") {
    const reason = reasons[`${refund.refund_id}:${action}`]?.trim() ?? "";
    if (reason.length < 5) {
      setError("Enter a meaningful reason of at least five characters.");
      return;
    }
    setBusyId(refund.refund_id);
    setError("");
    setNotice("");
    try {
      await request(`merchant-refunds/${refund.refund_id}/${action}`, {
        method: "POST",
        body: JSON.stringify(action === "review" ? { decision, reason } : { reason }),
      });
      setNotice(action === "review" ? "Refund review decision recorded." : "Second-person refund authorization recorded. No provider payment was executed.");
      setReasons((current) => ({ ...current, [`${refund.refund_id}:${action}`]: "" }));
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "The refund action failed.");
    } finally {
      setBusyId("");
    }
  }

  if (!admin) return <main className="admin-wrap"><section className="card admin-panel">
    <div className="admin-brand"><ShieldCheck size={22} /><span>REMIT OPERATIONS</span></div>
    <h2>Merchant refund governance</h2>
    <p className="muted">{error || "Checking administrator session…"}</p>
    <Link className="admin-link" href="/admin"><ArrowLeft size={15} /> Go to administrator sign in</Link>
  </section></main>;

  if (!["super_admin", "finance_admin"].includes(admin.role)) return <main className="admin-wrap"><section className="card admin-panel">
    <h2>Access restricted</h2><p className="muted">Your administrator role is not permitted to review or authorize merchant refunds.</p>
    <Link className="admin-link" href="/admin">Return to operations centre</Link>
  </section></main>;

  return <main className="admin-wrap">
    <div className="admin-heading">
      <div><p className="admin-eyebrow">FINANCIAL GOVERNANCE</p><h2>Merchant refund approvals</h2><p className="muted">Signed in as {admin.email} · {admin.role.replaceAll("_", " ")}</p></div>
      <div className="admin-toolbar"><Link className="btn btn-light" href="/admin"><ArrowLeft size={15} /> Operations centre</Link><button className="btn btn-light" onClick={() => void load()} disabled={loading}><RefreshCw size={15} /> Refresh</button></div>
    </div>
    <section className="card admin-panel">
      <div className="admin-panel-title"><div><h3>Refund queue</h3><p className="muted">Review and authorize are separate actions. The same administrator cannot perform both steps.</p></div>
        <label className="admin-filter">Status <select value={filter} onChange={(event) => setFilter(event.target.value)}><option value="">All statuses</option>{["requested", "approved", "authorized", "rejected", "processing", "succeeded", "failed"].map((status) => <option key={status} value={status}>{status}</option>)}</select></label>
      </div>
      {error && <p className="admin-alert" role="alert"><AlertCircle size={16} />{error}</p>}
      {notice && <p className="admin-success"><CheckCircle2 size={16} />{notice}</p>}
      {loading ? <p className="muted">Loading refund requests…</p> : refunds.length === 0 ? <p className="admin-empty">No refunds match this status.</p> : <div className="admin-table-wrap"><table className="admin-table">
        <thead><tr><th>Refund / merchant</th><th>Checkout</th><th>Amount</th><th>Status</th><th>Decision and controls</th></tr></thead>
        <tbody>{refunds.map((refund) => <tr key={refund.refund_id}>
          <td><strong>{refund.refund_ref}</strong><small>{refund.merchant_name}</small><small>Reason: {refund.reason}</small><small>Created {new Date(refund.created_at).toLocaleString()}</small></td>
          <td>{refund.checkout_reference}</td>
          <td><strong>{refund.amount} {refund.currency}</strong></td>
          <td><span className="admin-pill">{refund.status}</span>{refund.reviewed_at && <small>Reviewed {new Date(refund.reviewed_at).toLocaleString()}</small>}{refund.authorized_at && <small>Authorized {new Date(refund.authorized_at).toLocaleString()}</small>}</td>
          <td className="refund-action-cell">
            {refund.status === "requested" && <div className="refund-action"><textarea aria-label={`Review reason for ${refund.refund_ref}`} rows={2} minLength={5} placeholder="Review reason (required)" value={reasons[`${refund.refund_id}:review`] ?? ""} onChange={(event) => setReasons((current) => ({ ...current, [`${refund.refund_id}:review`]: event.target.value }))} /><div><button className="btn btn-primary" disabled={!!busyId} onClick={() => void act(refund, "review", "approve")}>Approve review</button><button className="btn btn-light" disabled={!!busyId} onClick={() => void act(refund, "review", "reject")}>Reject</button></div></div>}
            {refund.status === "approved" && <div className="refund-action"><small>Reviewer: {refund.reviewed_by_admin_id === admin.id ? "You (authorization blocked)" : refund.reviewed_by_admin_id ?? "Unknown"}</small><textarea aria-label={`Authorization reason for ${refund.refund_ref}`} rows={2} minLength={5} placeholder="Second-person authorization reason (required)" value={reasons[`${refund.refund_id}:authorize`] ?? ""} onChange={(event) => setReasons((current) => ({ ...current, [`${refund.refund_id}:authorize`]: event.target.value }))} /><button className="btn btn-primary" disabled={!!busyId || refund.reviewed_by_admin_id === admin.id} onClick={() => void act(refund, "authorize")}>Authorize refund</button>{refund.reviewed_by_admin_id === admin.id && <small>You reviewed this request. A different administrator must authorize it.</small>}</div>}
            {![ "requested", "approved" ].includes(refund.status) && <small>No further governance action is available in this queue.</small>}
          </td>
        </tr>)}</tbody>
      </table></div>}
    </section>
    <p className="admin-footnote">Authorization is not a payment instruction. This console does not call the payment provider, debit merchant balances, reverse ledger entries or confirm customer refunds. Provider execution and reconciliation require a separately controlled workflow.</p>
  </main>;
}
