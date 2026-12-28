"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeftRight, Send, Wallet as WalletIcon } from "lucide-react";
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
        setMessage("Sign in to view your personal REMIT account information.");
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
        if (active) {
          setCustomer(profile);
          setWallets(enriched);
        }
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
      <div><h2>Dashboard</h2><p>{customer ? `Welcome, ${customer.first_name}.` : "Your REMIT account overview."}</p></div>
    </div>
    {!loading && message && <section className="card content-card"><p className="muted">{message}</p><div className="balance-actions"><Link className="btn btn-primary" href="/login">Sign in</Link><Link className="btn btn-light" href="/register">Create account</Link></div></section>}
    {loading && <section className="card content-card"><p className="muted">Loading your account…</p></section>}
    {customer && <>
      <section className="grid">
        <div className="card balance-card">
          <p className="muted">Account status</p>
          <div className="balance account-status">{customer.status.replaceAll("_", " ")}</div>
          <p className="muted">{customer.email}</p>
          <div className="balance-actions">
            <Link className="btn btn-primary" href="/wallet"><WalletIcon size={15} /> View Wallet</Link>
            <Link className="btn btn-light" href="/send"><Send size={15} /> Send Money</Link>
          </div>
        </div>
        <div className="card">
          <h2 className="section-title">Quick links</h2>
          <Link className="quick-link" href="/send"><Send size={18} /> Send money <span>→</span></Link>
          <Link className="quick-link" href="/transactions"><ArrowLeftRight size={18} /> View transactions <span>→</span></Link>
          <Link className="quick-link" href="/wallet"><WalletIcon size={18} /> View wallets <span>→</span></Link>
        </div>
      </section>
      <section className="card content-card">
        <h2 className="section-title">Wallet balances</h2>
        {wallets.length === 0 ? <p className="muted">No wallets are currently available for this account.</p> : wallets.map((wallet) => <div className="wallet-row" key={wallet.wallet_id}><strong>{wallet.currency}</strong><strong>{wallet.balance === undefined ? "Balance unavailable" : Number(wallet.balance).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</strong></div>)}
        <p className="demo-notice">Account details and balances are retrieved from the REMIT backend. Transfers and deposits are not enabled.</p>
      </section>
    </>}
  </>;
}
