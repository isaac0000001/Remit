"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Activity, AlertCircle, ArrowRight, ClipboardList, LogOut, RefreshCw, Search, ShieldCheck, Users } from "lucide-react";

type Admin = { id: string; email: string; role: string };
type Customer = { id: string; first_name: string; last_name: string; email: string; phone_last4?: string | null; country: string; status: string; email_verified: boolean; created_at: string };
type CaseItem = { id: string; reference: string; customer_id: string; subject: string; category: string; status: string; priority: string; assigned_admin_id?: string | null; created_at: string; updated_at: string };
type Customer360 = { customer: Customer; cases: CaseItem[]; transfers: Array<{ id: string; source_amount: string; source_currency: string; destination_amount: string; destination_currency: string; status: string; created_at: string }>; compliance?: { kyc_status: string; aml_status: string } | null };
type CaseDetail = CaseItem & { description: string; resolution_code?: string | null; events: Array<{ event_type: string; details: string; created_at: string }>; notes: Array<{ visibility: string; body: string; created_at: string }> };

async function adminRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api/admin/${path.replace(/^\/+/, "")}`, {
    ...options, credentials: "same-origin", cache: "no-store",
    headers: { Accept: "application/json", ...(options.body ? { "Content-Type": "application/json" } : {}), ...options.headers },
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok) throw new Error(typeof payload?.detail === "string" ? payload.detail : "The request could not be completed.");
  return payload as T;
}

export default function AdminPage() {
  const [admin, setAdmin] = useState<Admin | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [selected, setSelected] = useState<Customer360 | null>(null);
  const [caseDetail, setCaseDetail] = useState<CaseDetail | null>(null);
  const [caseCustomerId, setCaseCustomerId] = useState("");
  const [caseSubject, setCaseSubject] = useState("");
  const [caseCategory, setCaseCategory] = useState("general");
  const [caseDescription, setCaseDescription] = useState("");
  const [casePriority, setCasePriority] = useState("normal");
  const [noteBody, setNoteBody] = useState("");
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadData = useCallback(async () => {
    setBusy(true); setError("");
    try {
      const [customerRows, caseRows] = await Promise.all([
        admin?.role === "support_agent" ? Promise.resolve([] as Customer[]) : adminRequest<Customer[]>("crm/customers?limit=50"),
        adminRequest<CaseItem[]>("crm/cases?limit=50"),
      ]);
      setCustomers(customerRows); setCases(caseRows);
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to load CRM data."); }
    finally { setBusy(false); }
  }, [admin]);

  useEffect(() => {
    let active = true;
    fetch("/api/admin/me", { credentials: "same-origin", cache: "no-store" })
      .then(async (r) => r.ok ? r.json() as Promise<Admin> : null)
      .then((value) => { if (active && value) setAdmin(value); })
      .catch(() => undefined);
    return () => { active = false; };
  }, []);

  useEffect(() => { if (admin) void loadData(); }, [admin, loadData]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const response = await fetch("/api/admin/login", {
        method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok) throw new Error(typeof payload?.detail === "string" ? payload.detail : "Administrator sign-in failed.");
      const profile = await adminRequest<Admin>("me");
      setAdmin(profile); setPassword(""); setNotice("Secure administrator session established.");
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to sign in."); }
    finally { setBusy(false); }
  }

  async function signOut() {
    await fetch("/api/admin/logout", { method: "POST", credentials: "same-origin" }).catch(() => undefined);
    setAdmin(null); setCustomers([]); setCases([]); setSelected(null);
  }

  async function openCase(id: string) {
    setError("");
    try { setCaseDetail(await adminRequest<CaseDetail>(`crm/cases/${id}`)); }
    catch (err) { setError(err instanceof Error ? err.message : "Unable to open case."); }
  }

  async function createCase(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      await adminRequest<CaseItem>("crm/cases", { method: "POST", body: JSON.stringify({ customer_id: caseCustomerId, category: caseCategory, subject: caseSubject, description: caseDescription, priority: casePriority }) });
      setCaseSubject(""); setCaseDescription(""); setCaseCustomerId("");
      setNotice("Support case created."); await loadData();
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to create support case."); }
    finally { setBusy(false); }
  }

  async function updateCaseStatus(status: string) {
    if (!caseDetail) return; setBusy(true); setError("");
    try {
      const updated = await adminRequest<CaseDetail>(`crm/cases/${caseDetail.id}`, { method: "PATCH", body: JSON.stringify({ status }) });
      setCaseDetail({ ...caseDetail, ...updated }); setNotice("Case status updated."); await loadData();
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to update case status."); }
    finally { setBusy(false); }
  }

  async function addCaseNote(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!caseDetail) return; setBusy(true); setError("");
    try {
      await adminRequest(`crm/cases/${caseDetail.id}/notes`, { method: "POST", body: JSON.stringify({ visibility: "customer", body: noteBody }) });
      setNoteBody(""); await openCase(caseDetail.id); setNotice("Customer-visible note added.");
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to add note."); }
    finally { setBusy(false); }
  }

  async function handleCustomerSearch(value: string) {
    setSearch(value);
    if (admin?.role !== "support_agent") return;
    if (value.trim().length < 2) { setCustomers([]); return; }
    try { setCustomers(await adminRequest<Customer[]>(`crm/customers?search=${encodeURIComponent(value.trim())}&limit=10`)); }
    catch (err) { setError(err instanceof Error ? err.message : "Unable to search customers."); }
  }

  async function openCustomer(id: string) {
    setError(""); setSelected(null);
    try { setSelected(await adminRequest<Customer360>(`crm/customers/${id}/360`)); }
    catch (err) { setError(err instanceof Error ? err.message : "Unable to open customer profile."); }
  }

  const filteredCustomers = customers.filter((c) => `${c.first_name} ${c.last_name} ${c.email} ${c.country}`.toLowerCase().includes(search.toLowerCase()));

  if (!admin) return <main className="admin-wrap">
    <section className="admin-login card">
      <div className="admin-brand"><ShieldCheck size={24} /><span>REMIT OPERATIONS</span></div>
      <h2>Administrator sign in</h2>
      <p className="muted">Restricted operations and customer support workspace.</p>
      {error && <p className="admin-alert" role="alert"><AlertCircle size={16} />{error}</p>}
      <form onSubmit={signIn} className="admin-form">
        <label htmlFor="admin-email">Work email</label><input id="admin-email" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <label htmlFor="admin-password">Password</label><input id="admin-password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        <button className="btn btn-primary" disabled={busy}>{busy ? "Signing in…" : "Sign in securely"}</button>
      </form>
      <p className="admin-footnote">Administrator access is separate from customer accounts. Access is enforced by the Remit API.</p>
    </section>
  </main>;

  return <main className="admin-wrap">
    <div className="admin-heading">
      <div><p className="admin-eyebrow">OPERATIONS CONTROL CENTRE</p><h2>Customer experience & CRM</h2><p className="muted">Signed in as {admin.email} · {admin.role.replaceAll("_", " ")}</p></div>
      <div className="admin-toolbar">{["super_admin", "finance_admin"].includes(admin.role) && <Link className="btn btn-light" href="/admin/refunds">Merchant refunds</Link>}<button className="btn btn-light" onClick={() => void loadData()} disabled={busy}><RefreshCw size={15} /> Refresh</button><button className="btn btn-light" onClick={() => void signOut()}><LogOut size={15} /> Sign out</button></div>
    </div>
    {error && <p className="admin-alert" role="alert"><AlertCircle size={16} />{error}</p>}
    {notice && <p className="admin-success">{notice}</p>}
    <div className="admin-stats">
      <article className="card admin-stat"><Users /><span>Customers loaded</span><strong>{customers.length}</strong></article>
      <article className="card admin-stat"><ClipboardList /><span>Support cases loaded</span><strong>{cases.length}</strong></article>
      <article className="card admin-stat"><Activity /><span>Open cases in queue</span><strong>{cases.filter((c) => !["closed", "resolved"].includes(c.status)).length}</strong></article>
    </div>
{admin.role !== "support_agent" && (
    <section className="card admin-panel">
      <div className="admin-panel-title"><div><h3>Customer directory</h3><p className="muted">Search customer records and open a restricted 360° profile.</p></div><span className="admin-count">{filteredCustomers.length} records</span></div>
      <div className="admin-search"><Search size={17} /><input aria-label="Search customers" placeholder="Search name, email or country" value={search} onChange={(e) => void handleCustomerSearch(e.target.value)} /></div>
      <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Customer</th><th>Country</th><th>Status</th><th>Email verified</th><th></th></tr></thead><tbody>
        {filteredCustomers.map((c) => <tr key={c.id}><td><strong>{c.first_name} {c.last_name}</strong><small>{c.email}</small></td><td>{c.country}</td><td><span className="admin-pill">{c.status.replaceAll("_", " ")}</span></td><td>{c.email_verified ? "Yes" : "No"}</td><td><button className="admin-link" onClick={() => void openCustomer(c.id)}>View profile <ArrowRight size={14} /></button></td></tr>)}
        {filteredCustomers.length === 0 && <tr><td colSpan={5} className="admin-empty">{busy ? "Loading customer records…" : "No matching customers found."}</td></tr>}
      </tbody></table></div>
    </section>
    )}
    {admin.role === "support_agent" && <section className="card admin-panel"><h3>Find a customer</h3><p className="muted">Search by name or email. Customer profiles are available only when you have an assigned support case.</p><div className="admin-search"><Search size={17} /><input aria-label="Search customers" placeholder="Enter at least 2 characters" value={search} onChange={(e) => void handleCustomerSearch(e.target.value)} /></div><div className="admin-table-wrap"><table className="admin-table"><tbody>{customers.map((c) => <tr key={c.id}><td><strong>{c.first_name} {c.last_name}</strong><small>{c.email}</small></td><td>{c.country}</td><td><button className="admin-link" type="button" onClick={() => setCaseCustomerId(c.id)}>Select customer</button></td></tr>)}</tbody></table></div></section>}

    <section className="card admin-panel">
      <div className="admin-panel-title"><div><h3>Support case queue</h3><p className="muted">Operational visibility; no wallet or transfer mutations are available here.</p></div><span className="admin-count">{cases.length} cases</span></div>
      <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Reference</th><th>Subject</th><th>Priority</th><th>Status</th><th>Last updated</th><th></th></tr></thead><tbody>
        {cases.map((c) => <tr key={c.id}><td><strong>{c.reference}</strong></td><td>{c.subject}</td><td><span className={`admin-pill priority-${c.priority}`}>{c.priority}</span></td><td>{c.status.replaceAll("_", " ")}</td><td>{new Date(c.updated_at).toLocaleDateString()}</td><td><button className="admin-link" onClick={() => void openCase(c.id)}>Open <ArrowRight size={14} /></button></td></tr>)}
        {cases.length === 0 && <tr><td colSpan={6} className="admin-empty">No support cases have been recorded.</td></tr>}
      </tbody></table></div>
    </section>
    {caseDetail && <section className="card admin-panel">
      <div className="admin-panel-title"><div><h3>{caseDetail.reference} · {caseDetail.subject}</h3><p className="muted">{caseDetail.category} · {caseDetail.priority} priority</p></div><button className="admin-link" onClick={() => setCaseDetail(null)}>Close case</button></div>
      <p>{caseDetail.description}</p>
      <div className="admin-case-actions"><label>Update status<select value={caseDetail.status} disabled={busy} onChange={(e) => void updateCaseStatus(e.target.value)}>{["new","triaged","assigned","in_progress","waiting_for_customer","waiting_for_partner","escalated","resolved","closed"].map((s) => <option key={s} value={s}>{s.replaceAll("_", " ")}</option>)}</select></label></div>
      <h4 className="admin-subheading">Case activity</h4>
      {caseDetail.events.map((event, i) => <div className="admin-list-row" key={`${event.event_type}-${event.created_at}-${i}`}><span>{event.event_type.replaceAll(".", " ")}</span><span>{new Date(event.created_at).toLocaleString()}</span></div>)}
      <h4 className="admin-subheading">Customer-visible notes</h4>
      {caseDetail.notes.map((note, i) => <div className="admin-note" key={`${note.created_at}-${i}`}><p>{note.body}</p><small>{new Date(note.created_at).toLocaleString()}</small></div>)}
      <form className="admin-note-form" onSubmit={addCaseNote}><label htmlFor="case-note">Add customer-visible note</label><textarea id="case-note" required minLength={1} maxLength={5000} rows={3} value={noteBody} onChange={(e) => setNoteBody(e.target.value)} /><button className="btn btn-primary" disabled={busy}>Add note</button></form>
    </section>}
    {selected && <section className="card admin-panel">
      <div className="admin-panel-title"><div><h3>Customer 360°</h3><p className="muted">{selected.customer.first_name} {selected.customer.last_name} · {selected.customer.email}</p></div><button className="admin-link" onClick={() => setSelected(null)}>Close profile</button></div>
      <div className="admin-profile-grid"><div><span>Account status</span><strong>{selected.customer.status}</strong></div><div><span>Country</span><strong>{selected.customer.country}</strong></div><div><span>Email verified</span><strong>{selected.customer.email_verified ? "Yes" : "No"}</strong></div><div><span>Phone ending</span><strong>{selected.customer.phone_last4 ? `•••• ${selected.customer.phone_last4}` : "Not available"}</strong></div>
        {selected.compliance && <><div><span>KYC status</span><strong>{selected.compliance.kyc_status}</strong></div><div><span>AML status</span><strong>{selected.compliance.aml_status}</strong></div></>}
      </div>
      <h4 className="admin-subheading">Recent transfers</h4>
      {selected.transfers.length ? selected.transfers.map((t) => <div className="admin-list-row" key={t.id}><span>{t.source_amount} {t.source_currency} → {t.destination_amount} {t.destination_currency}</span><span>{t.status.replaceAll("_", " ")}</span></div>) : <p className="muted">No transfer records.</p>}
      <h4 className="admin-subheading">Support history</h4>
      {selected.cases.length ? selected.cases.map((c) => <div className="admin-list-row" key={c.id}><span>{c.reference} · {c.subject}</span><span>{c.status.replaceAll("_", " ")}</span></div>) : <p className="muted">No support cases.</p>}
    </section>}
    <p className="admin-footnote">Customer data is displayed according to API role permissions. This workspace is not a payment console and cannot approve, debit, settle or release funds.</p>
  </main>;
}
