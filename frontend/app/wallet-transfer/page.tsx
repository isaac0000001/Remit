"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeftRight, CheckCircle2, Copy, ShieldCheck } from "lucide-react";
import { apiRequest, hasSession, type Wallet } from "@/lib/api";
import "./instant.css";

type Transfer = {
  id: string;
  sender_remit_id: string;
  recipient_remit_id: string;
  amount: string;
  currency: string;
  status: string;
  created_at: string;
  completed_at: string | null;
};

export default function WalletTransferPage() {
  const [wallets, setWallets] = useState<Wallet[]>([]);
  const [remitId, setRemitId] = useState("");
  const [recipient, setRecipient] = useState("");
  const [walletId, setWalletId] = useState("");
  const [amount, setAmount] = useState("");
  const [history, setHistory] = useState<Transfer[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [review, setReview] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [idempotencyKey, setIdempotencyKey] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      if (!(await hasSession())) {
        if (active) { setError("Sign in to use Remit-to-Remit transfers."); setLoading(false); }
        return;
      }
      try {
        const [identity, walletList, transfers] = await Promise.all([
          apiRequest<{ remit_id: string }>("/wallet-transfers/identity"),
          apiRequest<Wallet[]>("/wallets/"),
          apiRequest<Transfer[]>("/wallet-transfers/?limit=20"),
        ]);
        if (active) {
          setRemitId(identity.remit_id);
          setWallets(walletList.filter((wallet) => wallet.status === "active"));
          setHistory(transfers);
          if (walletList.length) setWalletId(walletList.find((wallet) => wallet.status === "active")?.wallet_id ?? "");
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Unable to load transfer information.");
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => { active = false; };
  }, []);

  function startReview(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const normalized = recipient.trim().toUpperCase();
    if (!/^RM[0-9A-F]{32}$/.test(normalized)) {
      setError("Enter a valid 34-character Remit ID.");
      return;
    }
    if (normalized === remitId) {
      setError("You cannot send a transfer to your own Remit ID.");
      return;
    }
    const parsed = Number(amount);
    if (!Number.isFinite(parsed) || parsed <= 0 || !/^\d+(\.\d{1,8})?$/.test(amount.trim())) {
      setError("Enter a positive amount with no more than 8 decimal places.");
      return;
    }
    if (!walletId) {
      setError("Select an active source wallet.");
      return;
    }
    setRecipient(normalized);
    setIdempotencyKey(crypto.randomUUID());
    setReview(true);
  }

  async function confirmTransfer() {
    setSubmitting(true);
    setError("");
    try {
      const transfer = await apiRequest<Transfer>("/wallet-transfers/", {
        method: "POST",
        headers: { "Idempotency-Key": idempotencyKey },
        body: JSON.stringify({
          recipient_remit_id: recipient,
          sender_wallet_id: walletId,
          amount,
        }),
      });
      setMessage(transfer.status === "completed" ? "Transfer completed successfully." : "Transfer accepted and is awaiting completion.");
      setHistory((current) => [transfer, ...current.filter((item) => item.id !== transfer.id)]);
      setReview(false);
      setRecipient("");
      setAmount("");
      setIdempotencyKey("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "The transfer could not be completed. You can safely retry this request.");
    } finally {
      setSubmitting(false);
    }
  }

  async function copyId() {
    try { await navigator.clipboard.writeText(remitId); setMessage("Your Remit ID has been copied."); }
    catch { setError("Unable to copy automatically. Select and copy your Remit ID."); }
  }

  return <>
    <div className="page-heading instant-heading"><div><p className="admin-eyebrow">REMIT INSTANT</p><h2>Move money, directly.</h2><p>Send funds to another eligible Remit customer using their unique Remit ID.</p></div><span className="instant-live-label"><span /> Internal transfers</span></div>
    <section className="instant-hero"><div><span className="instant-kicker">PERSON-TO-PERSON PAYMENTS</span><h3>Your people. Your money. One Remit network.</h3><p>Transfer between eligible Remit customers with clear confirmation and ledger-backed posting.</p></div><div className="instant-hero-mark"><ArrowLeftRight size={34} /></div></section>
    {loading && <section className="card content-card"><p className="muted">Loading your Remit transfer account…</p></section>}
    {!loading && error && <p className="form-error" role="alert"><Link href="/login">Sign in</Link> · {error}</p>}
    {!loading && remitId && <>
      <section className="card content-card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
          <div><p className="muted">Your personal Remit ID</p><strong style={{ fontSize: 19, letterSpacing: 1 }}>{remitId}</strong></div>
          <button className="btn btn-light" type="button" onClick={copyId}><Copy size={16} /> Copy ID</button>
        </div>
      </section>
      <section className="card content-card">
        <h3 className="section-title"><ArrowLeftRight size={18} /> Send to a Remit customer</h3>
        {message && <p className="admin-success" role="status"><CheckCircle2 size={16} />{message}</p>}
        {error && !loading && <p className="form-error" role="alert">{error}</p>}
        {!review ? <form className="auth-form" onSubmit={startReview}>
          <label htmlFor="recipient-remit-id">Recipient Remit ID</label>
          <input id="recipient-remit-id" value={recipient} onChange={(event) => setRecipient(event.target.value.toUpperCase())} placeholder="RM followed by 32 characters" maxLength={34} required />
          <label htmlFor="source-wallet">From wallet</label>
          <select id="source-wallet" value={walletId} onChange={(event) => setWalletId(event.target.value)} required>
            <option value="">Select a wallet</option>
            {wallets.map((wallet) => <option key={wallet.wallet_id} value={wallet.wallet_id}>{wallet.currency} · {wallet.status}</option>)}
          </select>
          <label htmlFor="transfer-amount">Amount</label>
          <input id="transfer-amount" inputMode="decimal" value={amount} onChange={(event) => setAmount(event.target.value)} placeholder="0.00" required />
          <button className="btn btn-primary" type="submit" disabled={!wallets.length}>Review transfer</button>
        </form> : <div className="auth-form">
          <p className="muted">Please verify these details. The transfer will be submitted only after you confirm.</p>
          <div className="wallet-row"><span>Recipient</span><strong>{recipient}</strong></div>
          <div className="wallet-row"><span>From</span><strong>{wallets.find((wallet) => wallet.wallet_id === walletId)?.currency ?? "—"} wallet</strong></div>
          <div className="wallet-row"><span>Amount</span><strong>{wallets.find((wallet) => wallet.wallet_id === walletId)?.currency} {Number(amount).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 8 })}</strong></div>
          <p className="demo-notice">Transfers are same-currency only. Confirm the recipient ID carefully. A completed transfer cannot be cancelled from this screen.</p>
          <button className="btn btn-primary" type="button" onClick={confirmTransfer} disabled={submitting}>{submitting ? "Submitting…" : "Confirm and send"}</button>
          <button className="btn btn-light" type="button" onClick={() => setReview(false)} disabled={submitting}>Go back</button>
        </div>}
        {!wallets.length && <p className="muted">No active wallets are available for sending.</p>}
        <div className="wallet-actions" style={{ marginTop: 20 }}>
          <div><ShieldCheck size={20} /><strong>Ledger-protected transfer</strong><p>Transfers use the Remit double-entry ledger and available-balance checks. No external payout or merchant checkout is involved.</p></div>
        </div>
      </section>
      <section className="card content-card">
        <h3 className="section-title">Recent Remit transfers</h3>
        {history.length === 0 ? <p className="muted">No internal transfers yet.</p> : history.map((item) => <div className="transaction" key={item.id}>
          <div><p className="transaction-name">{item.sender_remit_id === remitId ? "Sent to" : "Received from"} {item.sender_remit_id === remitId ? item.recipient_remit_id : item.sender_remit_id}</p><p className="transaction-date">{new Date(item.created_at).toLocaleString()}</p></div>
          <div className="transaction-right"><p className="transaction-amount">{item.currency} {Number(item.amount).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 8 })}</p><span className="status">{item.status}</span></div>
        </div>)}
      </section>
    </>}
  </>;
}
