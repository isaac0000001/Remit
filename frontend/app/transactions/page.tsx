"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Activity, ArrowDownLeft, ArrowUpRight, Search, SlidersHorizontal } from "lucide-react";
import { apiRequest, hasSession, type Transfer } from "@/lib/api";

const TRANSACTION_PAGE_LIMIT = 50;

export default function TransactionsPage() {
  const [items, setItems] = useState<Transfer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState(false);
  const [moreError, setMoreError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      if (!(await hasSession())) {
        if (active) { setError("Sign in to view your transaction history."); setLoading(false); }
        return;
      }
      try {
        const result = await apiRequest<Transfer[]>(`/transfers/?limit=${TRANSACTION_PAGE_LIMIT}&offset=0`);
        if (active) { setItems(result); setHasMore(result.length === TRANSACTION_PAGE_LIMIT); }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Could not load transactions.");
      } finally { if (active) setLoading(false); }
    }
    void load();
    return () => { active = false; };
  }, []);

  async function loadMore() {
    if (loadingMore || !hasMore) return;
    setLoadingMore(true);
    setMoreError("");
    try {
      const result = await apiRequest<Transfer[]>(`/transfers/?limit=${TRANSACTION_PAGE_LIMIT}&offset=${items.length}`);
      setItems((current) => {
        const known = new Set(current.map((item) => item.id));
        return [...current, ...result.filter((item) => !known.has(item.id))];
      });
      setHasMore(result.length === TRANSACTION_PAGE_LIMIT);
    } catch (err) {
      setMoreError(err instanceof Error ? err.message : "Could not load older transactions.");
    } finally {
      setLoadingMore(false);
    }
  }

  const filtered = useMemo(() => items.filter((item) => {
    const matchesStatus = statusFilter === "all" || item.status.toLowerCase() === statusFilter;
    const search = query.trim().toLowerCase();
    const matchesQuery = !search || [item.beneficiary_name, item.source_currency, item.destination_currency, item.status].some((value) => value.toLowerCase().includes(search));
    return matchesStatus && matchesQuery;
  }), [items, query, statusFilter]);

  return <>
    <div className="page-heading"><div><p className="admin-eyebrow">ACCOUNT ACTIVITY</p><h2>Transactions</h2><p>One clear view of your transfer activity and payment history.</p></div><Link className="btn btn-light" href="/send">New transfer <ArrowUpRight size={15}/></Link></div>
    <section className="activity-summary-grid">
      <article className="card activity-summary"><span className="activity-summary-icon"><Activity size={18}/></span><div><small>Transfers loaded</small><strong>{loading ? "—" : items.length}</strong></div></article>
      <article className="card activity-summary"><span className="activity-summary-icon"><ArrowUpRight size={18}/></span><div><small>Completed</small><strong>{loading ? "—" : items.filter((x)=>x.status.toLowerCase()==="completed" || x.status.toLowerCase()==="succeeded").length}</strong></div></article>
      <article className="card activity-summary"><span className="activity-summary-icon"><SlidersHorizontal size={18}/></span><div><small>Shown below</small><strong>{loading ? "—" : filtered.length}</strong></div></article>
    </section>
    <section className="card content-card activity-card">
      <div className="section-heading"><div><h3 className="section-title">Transfer history</h3><p className="muted">Recent records returned by your Remit account.</p></div><span className="wallet-count">{items.length} loaded</span></div>
      <div className="activity-toolbar"><label className="activity-search"><Search size={16}/><input value={query} onChange={(event)=>setQuery(event.target.value)} placeholder="Search name, currency or status" aria-label="Search transactions"/></label><label className="activity-filter"><span>Filter</span><select value={statusFilter} onChange={(event)=>setStatusFilter(event.target.value)} aria-label="Filter transaction status"><option value="all">All statuses</option><option value="pending">Pending</option><option value="processing">Processing</option><option value="completed">Completed</option><option value="succeeded">Succeeded</option><option value="failed">Failed</option><option value="rejected">Rejected</option></select></label></div>
      {loading && <div className="wallet-loading"><span className="loading-dot"/> Loading transaction history…</div>}
      {!loading && error && <p className="form-error" role="alert">{error} <Link href="/login">Sign in</Link></p>}
      {!loading && !error && filtered.length === 0 && <div className="empty-state"><Activity size={29}/><strong>{items.length ? "No matching transactions" : "No transfers found"}</strong><p className="muted">{items.length ? "Try another search or status filter." : "Your completed and pending transfers will appear here."}</p></div>}
      {!loading && !error && filtered.map((item) => {
        const completed = ["completed","succeeded"].includes(item.status.toLowerCase());
        return <article className="transaction activity-transaction" key={item.id}>
          <div className="transaction-left"><div className="transaction-icon">{completed ? <ArrowDownLeft size={18}/> : <ArrowUpRight size={18}/>}</div><div><p className="transaction-name">{item.beneficiary_name}</p><p className="transaction-date">{item.source_currency} to {item.destination_currency} · {new Date(item.created_at).toLocaleString()}</p></div></div>
          <div className="transaction-right"><p className="transaction-amount">{item.source_currency} {Number(item.source_amount).toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</p><span className={`status activity-status ${completed ? "is-complete" : ""}`}>{item.status}</span></div>
        </article>;
      })}
      {!loading && !error && hasMore && <div className="activity-load-more"><button className="btn btn-light" type="button" onClick={loadMore} disabled={loadingMore}>{loadingMore ? "Loading older activity…" : "Load older transactions"}</button>{moreError && <p className="form-error" role="alert">{moreError}</p>}</div>}
      {!loading && !error && !hasMore && items.length > 0 && <p className="activity-history-end">You’re viewing all available transfer records.</p>}
    </section>
    <p className="demo-notice">This view displays transfer records returned by your account. It does not include unposted activity or guarantee that an external payout has settled unless the transaction status confirms it.</p>
  </>;
}
