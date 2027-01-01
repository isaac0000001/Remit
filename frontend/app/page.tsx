"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeftRight, Building2, ChevronRight, CreditCard, Globe2, Send, ShieldCheck, Sparkles, Wallet as WalletIcon } from "lucide-react";
import { apiRequest, hasSession, type Customer, type Wallet } from "@/lib/api";

export default function HomePage() {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [wallets, setWallets] = useState<Wallet[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      if (!(await hasSession())) {
        setMessage("Sign in to see your personal Remit account overview.");
        setLoading(false);
        return;
      }
      try {
        const [profile, walletList] = await Promise.all([
          apiRequest<Customer>("/auth/me"),
          apiRequest<Wallet[]>("/wallets/"),
        ]);
        const enriched = await Promise.all(walletList.map(async (wallet) => {
          try {
            const balance = await apiRequest<{ balance: string }>(`/wallets/${wallet.wallet_id}/balance`);
            return { ...wallet, balance: balance.balance };
          } catch {
            return wallet;
          }
        }));
        if (active) { setCustomer(profile); setWallets(enriched); }
      } catch (err) {
        if (active) setMessage(err instanceof Error ? err.message : "Unable to load account information.");
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => { active = false; };
  }, []);

  return <>
    <div className="page-heading">
      <div><h2>Your financial world, in one place.</h2><p>{customer ? `Welcome back, ${customer.first_name}. Here’s your account at a glance.` : "A clearer way to manage money across borders."}</p></div>
    </div>
    {!loading && message && <section className="card content-card"><p className="muted">{message}</p><div className="balance-actions"><Link className="btn btn-primary" href="/login">Sign in securely</Link><Link className="btn btn-light" href="/register">Create your account</Link></div></section>}
    {loading && <section className="card content-card"><p className="muted">Loading your account overview…</p></section>}
    {customer && <>
      <section className="grid">
        <div className="card balance-card">
          <p className="muted">REMIT ACCOUNT · ACCOUNT STATUS</p>
          <div className="balance account-status">{customer.status.replaceAll("_", " ")}</div>
          <p className="muted">{customer.email}</p>
          <div className="balance-actions">
            <Link className="btn btn-primary" href="/wallet"><WalletIcon size={15} /> Open wallet</Link>
            <Link className="btn btn-light" href="/wallet-transfer"><ArrowLeftRight size={15} /> Send to Remit user</Link>
          </div>
        </div>
        <div className="card">
          <h2 className="section-title">Your shortcuts</h2>
          <Link className="quick-link" href="/send"><Send size={17} /> International transfer <ChevronRight size={16} /></Link>
          <Link className="quick-link" href="/wallet-transfer"><ArrowLeftRight size={17} /> Remit Instant <ChevronRight size={16} /></Link>
          <Link className="quick-link" href="/transactions"><ArrowLeftRight size={17} /> Account activity <ChevronRight size={16} /></Link>
        </div>
      </section>
      <section className="card content-card">
        <div className="section-heading"><h2 className="section-title">Your wallets</h2><Link href="/wallet">Manage wallets →</Link></div>
        {wallets.length === 0 ? <p className="muted">No wallets are currently available for this account.</p> : wallets.map((wallet) => <div className="wallet-row" key={wallet.wallet_id}><div><strong>{wallet.currency} wallet</strong><p className="muted">{wallet.status}</p></div><strong className="wallet-amount">{wallet.balance === undefined ? "Balance unavailable" : `${wallet.currency} ${Number(wallet.balance).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}</strong></div>)}
        <p className="demo-notice">Balances are retrieved from the Remit ledger. Deposit and international payout services remain unavailable until their approved payment integrations are enabled.</p>
      </section>
      <section className="content-card">
        <div className="section-heading"><div><h2 className="section-title">The Remit ecosystem</h2><p className="muted">A connected suite for personal, business and institutional finance.</p></div><Link href="/products">Explore all products <ChevronRight size={15}/></Link></div>
        <div className="product-grid">
          <Link className="product-tile product-tile-link" href="/wallet"><span className="product-icon"><Globe2 size={20}/></span><div><h3>Global Account</h3><p>Multi-currency money management and account services.</p></div><span className="product-state">Open wallet</span></Link>
          <Link className="product-tile product-tile-link" href="/business"><span className="product-icon"><Building2 size={20}/></span><div><h3>Remit Business</h3><p>Business payments, team controls and treasury tools.</p></div><span className="product-state">Explore</span></Link>
          <Link className="product-tile product-tile-link" href="/merchant"><span className="product-icon"><CreditCard size={20}/></span><div><h3>Remit Pay</h3><p>Merchant acceptance and settlement services.</p></div><span className="product-state">Explore</span></Link>
          <Link className="product-tile product-tile-link" href="/security"><span className="product-icon"><ShieldCheck size={20}/></span><div><h3>Remit Shield</h3><p>Account protection, risk monitoring and safer payments.</p></div><span className="product-state">Explore</span></Link>
        </div>
      </section>
    </>}
  </>;
}
