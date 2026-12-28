"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowUpRight } from "lucide-react";
import { apiRequest, hasSession, type Transfer } from "@/lib/api";

export default function TransactionsPage() {
  const [items, setItems] = useState<Transfer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      if (!(await hasSession())) {
        setError("Sign in to view your transaction history.");
        setLoading(false);
        return;
      }
      try {
        const result = await apiRequest<Transfer[]>("/transfers/?limit=50&offset=0");
        if (active) setItems(result);
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Could not load transactions.");
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => { active = false; };
  }, []);

  return <>
    <div className="page-heading"><div><h2>Transactions</h2><p>Your actual transfer history from REMIT.</p></div></div>
    <section className="card content-card"><h3 className="section-title">Transaction history</h3>
      {loading && <p className="muted">Loading transactions…</p>}
      {!loading && error && <p className="form-error" role="alert">{error} <Link href="/login">Sign in</Link></p>}
      {!loading && !error && items.length === 0 && <div className="empty-state"><ArrowUpRight size={28} /><p>No transfers found.</p><p className="muted">Your completed and pending transfers will appear here.</p></div>}
      {items.map((item) => <div className="transaction" key={item.id}>
        <div className="transaction-left"><div className="transaction-icon"><ArrowUpRight size={19} /></div><div><p className="transaction-name">{item.beneficiary_name}</p><p className="transaction-date">{item.source_currency} to {item.destination_currency} · {new Date(item.created_at).toLocaleString()}</p></div></div>
        <div className="transaction-right"><p className="transaction-amount">{item.source_currency} {Number(item.source_amount).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</p><span className="status">{item.status}</span></div>
      </div>)}
    </section>
  </>;
}
