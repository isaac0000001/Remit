"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Plus, Send, Wallet as WalletIcon } from "lucide-react";
import { apiRequest, clearToken, getToken, type Wallet } from "@/lib/api";

export default function WalletPage() {
  const [wallets, setWallets] = useState<Wallet[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      if (!getToken()) {
        setError("Sign in to view your wallets.");
        setLoading(false);
        return;
      }
      try {
        const result = await apiRequest<Wallet[]>("/wallets/");
        const withBalances = await Promise.all(result.map(async (wallet) => {
          try {
            const balance = await apiRequest<{ balance: string }>(`/wallets/${wallet.wallet_id}/balance`);
            return { ...wallet, balance: balance.balance };
          } catch {
            return wallet;
          }
        }));
        if (active) setWallets(withBalances);
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Could not load wallets.");
          if (!getToken()) clearToken();
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => { active = false; };
  }, []);

  return <>
    <div className="page-heading"><div><h2>Wallet</h2><p>Your balances from the REMIT ledger.</p></div></div>
    <section className="card content-card">
      <h3 className="section-title">Your wallets</h3>
      {loading && <p className="muted">Loading your wallets…</p>}
      {!loading && error && <p className="form-error" role="alert">{error} <Link href="/login">Sign in</Link></p>}
      {!loading && !error && wallets.length === 0 && <div className="empty-state"><WalletIcon size={28} /><p>No wallets are available on this account yet.</p><p className="muted">Wallet creation is currently restricted to approved active accounts.</p></div>}
      {wallets.map((wallet) => <div className="wallet-row" key={wallet.wallet_id}>
        <div><strong>{wallet.currency} wallet</strong><p className="muted">{wallet.status}</p></div>
        <strong className="wallet-amount">{wallet.balance === undefined ? "Balance unavailable" : `${wallet.currency} ${Number(wallet.balance).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}</strong>
      </div>)}
    </section>
    <section className="card content-card"><h3 className="section-title">Wallet actions</h3><div className="wallet-actions"><div><Plus size={20} /><strong>Add money</strong><p>Deposits are not enabled yet.</p></div><div><Send size={20} /><strong>Send money</strong><p>Transfers are not enabled yet.</p></div></div><Link className="btn btn-primary wallet-send-link" href="/send">Go to Send Money</Link><p className="demo-notice">Balances shown above come from the backend ledger. No deposit or payout action is available from this page.</p></section>
  </>;
}
