"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ArrowDownLeft, ArrowUpRight, CircleHelp, Plus, Send, Wallet as WalletIcon } from "lucide-react";
import { apiRequest, hasSession, type Wallet } from "@/lib/api";

function formatBalance(currency: string, value: string | undefined) {
  if (value === undefined) return "Balance unavailable";
  const amount = Number(value);
  if (!Number.isFinite(amount)) return "Balance unavailable";
  return new Intl.NumberFormat(undefined, { style: "currency", currency, minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(amount);
}

export default function WalletPage() {
  const [wallets, setWallets] = useState<Wallet[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      if (!(await hasSession())) {
        if (active) { setError("Sign in to view your wallets."); setLoading(false); }
        return;
      }
      try {
        const result = await apiRequest<Wallet[]>("/wallets/");
        const withBalances = await Promise.all(result.map(async (wallet) => {
          try {
            const balance = await apiRequest<{ balance: string }>(`/wallets/${wallet.wallet_id}/balance`);
            return { ...wallet, balance: balance.balance };
          } catch { return wallet; }
        }));
        if (active) setWallets(withBalances);
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Could not load wallets.");
      } finally { if (active) setLoading(false); }
    }
    void load();
    return () => { active = false; };
  }, []);

  const activeWallets = useMemo(() => wallets.filter((wallet) => wallet.status.toLowerCase() === "active"), [wallets]);

  return <>
    <div className="page-heading">
      <div><p className="admin-eyebrow">YOUR MONEY</p><h2>Global wallets</h2><p>Manage your currency accounts and view ledger-backed balances.</p></div>
      <Link className="btn btn-light" href="/transactions">View activity <ArrowUpRight size={15} /></Link>
    </div>
    <section className="wallet-overview">
      <div className="wallet-overview-copy"><span className="wallet-overview-label">ACCOUNT OVERVIEW</span><h3>{loading ? "Loading your accounts…" : activeWallets.length.toString().padStart(2, "0")}</h3><p>Active currency wallets</p></div>
      <div className="wallet-overview-mark"><WalletIcon size={30} strokeWidth={1.5} /></div>
    </section>
    <section className="content-card card wallet-list-card">
      <div className="section-heading"><div><h3 className="section-title">Your currency accounts</h3><p className="muted">Balances are read from the Remit ledger.</p></div><span className="wallet-count">{wallets.length} {wallets.length === 1 ? "wallet" : "wallets"}</span></div>
      {loading && <div className="wallet-loading"><span className="loading-dot" /> Loading secure account data…</div>}
      {!loading && error && <p className="form-error" role="alert">{error} <Link href="/login">Sign in</Link></p>}
      {!loading && !error && wallets.length === 0 && <div className="empty-state"><WalletIcon size={30} /><strong>No currency wallets yet</strong><p className="muted">Wallet creation is currently restricted to approved active accounts.</p></div>}
      {!loading && !error && wallets.map((wallet) => <article className="wallet-account" key={wallet.wallet_id}>
        <div className="wallet-currency-mark">{wallet.currency.slice(0, 1)}</div>
        <div className="wallet-account-details"><strong>{wallet.currency} account</strong><span>{wallet.currency} wallet · {wallet.status}</span></div>
        <div className="wallet-account-balance"><strong>{formatBalance(wallet.currency, wallet.balance)}</strong><span>Available ledger balance</span></div>
        <span className={`wallet-status ${wallet.status.toLowerCase() === "active" ? "is-active" : ""}`}>{wallet.status}</span>
      </article>)}
    </section>
    <section className="wallet-feature-grid">
      <article className="card wallet-feature"><div className="wallet-feature-icon"><ArrowDownLeft size={19} /></div><div><h3>Receive money</h3><p>Receiving account details and local collection rails will appear when approved partners are connected.</p><span className="feature-state">Partner integration pending</span></div></article>
      <article className="card wallet-feature"><div className="wallet-feature-icon"><Send size={19} /></div><div><h3>Move money</h3><p>Send funds to another Remit customer using Remit Instant, subject to account and wallet eligibility.</p><Link href="/wallet-transfer">Open Remit Instant <ArrowUpRight size={14} /></Link></div></article>
    </section>
    <div className="wallet-safety-note"><CircleHelp size={17} /><p><strong>Balance and funds safety.</strong> This page displays ledger balances only. Deposits, card funding and external payouts remain unavailable until the relevant payment partners and controls are approved.</p></div>
  </>;
}
