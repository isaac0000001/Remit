import Link from "next/link";
import { ArrowLeftRight, ArrowUpRight, CheckCircle2, Clock3, Globe2, LockKeyhole, ShieldCheck } from "lucide-react";

const corridors = [
  { flag: "🇬🇧", name: "United Kingdom", currency: "GBP", destination: "Nigeria · NGN" },
  { flag: "🇺🇸", name: "United States", currency: "USD", destination: "Nigeria · NGN" },
  { flag: "🇨🇦", name: "Canada", currency: "CAD", destination: "Nigeria · NGN" },
  { flag: "🇦🇪", name: "United Arab Emirates", currency: "AED", destination: "Nigeria · NGN" },
  { flag: "🇪🇺", name: "Europe", currency: "EUR", destination: "Nigeria · NGN" },
];

export default function SendPage() {
  return <>
    <div className="page-heading send-page-heading"><div><p className="admin-eyebrow">CROSS-BORDER PAYMENTS</p><h2>International transfers</h2><p>Send money across borders with clear pricing, trusted payment partners and reliable payout options.</p></div><span className="send-status"><Clock3 size={13}/> Preparing launch</span></div>
    <section className="send-hero">
      <div className="send-hero-copy"><span className="send-hero-kicker"><Globe2 size={14}/> REMIT GLOBAL TRANSFERS</span><h3>Move money across borders. With confidence.</h3><p>We are preparing the first Remit corridors with a focus on transparent FX quotes, dependable payout partners and clear transfer tracking.</p><div className="send-hero-actions"><Link className="btn btn-light" href="/wallet-transfer">Send to a Remit user <ArrowUpRight size={15}/></Link><Link className="send-text-link" href="/transactions">View transfer activity</Link></div></div>
      <div className="send-hero-visual" aria-hidden="true"><div className="send-globe"><Globe2 size={52}/></div><span className="send-visual-caption">CONNECTED FINANCIAL NETWORK</span></div>
    </section>
    <section className="send-section"><div className="send-section-heading"><div><p className="admin-eyebrow">INITIAL CORRIDOR PRIORITIES</p><h3>Markets we are preparing</h3><p>These are launch priorities, not currently available payout routes.</p></div><span className="wallet-count">5 priority markets</span></div>
      <div className="corridor-grid">{corridors.map((item)=><article className="corridor-card" key={item.currency}><span className="corridor-flag">{item.flag}</span><div className="corridor-main"><strong>{item.name}</strong><span>{item.currency} → {item.destination}</span></div><span className="corridor-state"><Clock3 size={12}/> Preparing</span></article>)}</div>
    </section>
    <section className="send-section"><div className="send-section-heading"><div><p className="admin-eyebrow">THE REMIT TRANSFER EXPERIENCE</p><h3>What every transfer should include</h3></div></div>
      <div className="send-benefit-grid">
        <article className="card send-benefit"><span><CheckCircle2 size={18}/></span><div><strong>Transparent quote</strong><p>See the exchange rate, transfer fee, payout amount and quote expiry before confirming.</p></div></article>
        <article className="card send-benefit"><span><ShieldCheck size={18}/></span><div><strong>Protected payments</strong><p>Identity, sanctions, fraud and transaction checks before funds move.</p></div></article>
        <article className="card send-benefit"><span><ArrowLeftRight size={18}/></span><div><strong>SmartRoute</strong><p>Compare eligible routes by total cost, speed, reliability and provider health.</p></div></article>
        <article className="card send-benefit"><span><LockKeyhole size={18}/></span><div><strong>Trackable status</strong><p>Clear progress from quote and confirmation through payout and reconciliation.</p></div></article>
      </div>
    </section>
    <section className="send-readiness"><LockKeyhole size={19}/><div><strong>Why international transfers are not enabled yet</strong><p>Remit will only open a corridor when payment and payout partners, licensing coverage, customer verification, safeguarding, FX liquidity and settlement reconciliation are ready. This page does not accept funds or initiate a transfer.</p></div></section>
    <p className="demo-notice">International transfer initiation is currently unavailable. No live exchange rate, payout promise or estimated receive amount is displayed until an approved provider returns a verifiable quote.</p>
  </>;
}
