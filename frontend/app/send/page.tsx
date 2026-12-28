"use client";

import { useMemo, useState } from "react";

const rates: Record<string, number> = { NGN: 1450, EUR: 0.92, GBP: 0.79 };
const symbols: Record<string, string> = { NGN: "₦", EUR: "€", GBP: "£" };

export default function SendPage() {
  const [amount, setAmount] = useState("100");
  const [currency, setCurrency] = useState("NGN");
  const [message, setMessage] = useState("");
  const converted = useMemo(() => {
    const value = Number(amount);
    if (!Number.isFinite(value) || value < 0) return "0.00";
    return (value * rates[currency]).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }, [amount, currency]);

  return <>
    <div className="page-heading"><div><h2>Send Money</h2><p>Prepare an international transfer.</p></div></div>
    <section className="card content-card">
      <h3 className="section-title">Transfer estimate</h3>
      <p className="muted page-intro">Enter an amount to preview an indicative currency conversion.</p>
      <div className="form-grid">
        <div className="field"><label htmlFor="send-amount">YOU SEND (USD)</label><input id="send-amount" type="number" min="0" step="0.01" value={amount} onChange={(event) => setAmount(event.target.value)} /></div>
        <div className="field"><label htmlFor="receive-currency">RECIPIENT CURRENCY</label><select id="receive-currency" value={currency} onChange={(event) => setCurrency(event.target.value)}><option value="NGN">Nigerian Naira (NGN)</option><option value="EUR">Euro (EUR)</option><option value="GBP">British Pound (GBP)</option></select></div>
      </div>
      <div className="estimate-box"><p className="muted">Estimated recipient amount</p><h2>{symbols[currency]}{converted}</h2><p className="muted">Illustrative rate only. Fees and live exchange rates are not connected.</p></div>
      <button className="send-button" type="button" onClick={() => setMessage("Transfer initiation is not enabled. This is a preview only; no money will be moved.")}>Preview Transfer</button>
      {message && <p className="demo-notice" role="status">{message}</p>}
      <p className="demo-notice">DEMO ENVIRONMENT: You cannot send or receive real money from this page yet.</p>
    </section>
  </>;
}
