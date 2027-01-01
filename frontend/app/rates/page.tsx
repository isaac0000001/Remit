import { ArrowLeftRight, Clock3, Globe2, ShieldCheck } from "lucide-react";

const corridors = [
  { pair: "GBP → NGN", route: "United Kingdom to Nigeria", state: "Preparing" },
  { pair: "USD → NGN", route: "United States to Nigeria", state: "Preparing" },
  { pair: "CAD → NGN", route: "Canada to Nigeria", state: "Preparing" },
  { pair: "AED → NGN", route: "United Arab Emirates to Nigeria", state: "Preparing" },
  { pair: "EUR → NGN", route: "Europe to Nigeria", state: "Preparing" },
];

export default function RatesPage() {
  return <>
    <div className="page-heading"><div><p className="admin-eyebrow">GLOBAL EXCHANGE</p><h2>Exchange & FX</h2><p>Transparent currency conversion, built around verified provider quotes.</p></div></div>
    <section className="fx-intro-card">
      <div className="fx-intro-icon"><Globe2 size={25} /></div>
      <div><span className="wallet-overview-label">REMIT EXCHANGE</span><h3>Know your rate before you move.</h3><p>Remit will show the provider quote, fees, delivery amount and quote expiry before a transfer is confirmed.</p></div>
      <span className="feature-state">Live FX integration pending</span>
    </section>
    <section className="card content-card">
      <div className="section-heading"><div><h3 className="section-title">Priority corridors</h3><p className="muted">Initial international routes being prepared for launch.</p></div><span className="wallet-count">{corridors.length} routes</span></div>
      <div className="fx-corridor-list">{corridors.map((item) => <div className="fx-corridor" key={item.pair}><div className="fx-pair-icon"><ArrowLeftRight size={17} /></div><div className="fx-corridor-copy"><strong>{item.pair}</strong><span>{item.route}</span></div><span className="feature-state">{item.state}</span></div>)}</div>
    </section>
    <section className="wallet-feature-grid">
      <article className="card wallet-feature"><div className="wallet-feature-icon"><ShieldCheck size={19} /></div><div><h3>Verified quotes only</h3><p>No manually entered or stale exchange rates are presented as executable prices.</p></div></article>
      <article className="card wallet-feature"><div className="wallet-feature-icon"><Clock3 size={19} /></div><div><h3>Time-limited pricing</h3><p>When enabled, each quote will show its expiry, fees and final recipient amount before confirmation.</p></div></article>
    </section>
    <p className="demo-notice">Live exchange rates and conversion are not yet available. No rate displayed here is a live quote, and this page cannot initiate a currency conversion.</p>
  </>;
}
