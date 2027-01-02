"use client";

import Link from "next/link";
import { ArrowDownLeft, ArrowUpRight, ArrowLeftRight, BookOpen, Code2, FileCheck2, LockKeyhole, RefreshCw, ShieldCheck, Store, WalletCards, Webhook } from "lucide-react";

const capabilities = [
  { icon: WalletCards, title: "Hosted checkout", text: "A secure, branded payment journey for customers, with provider-backed payment verification." },
  { icon: ArrowDownLeft, title: "Merchant settlement", text: "Posted collections are credited to a dedicated merchant ledger balance, separate from personal wallets." },
  { icon: RefreshCw, title: "Refund governance", text: "Submit and track refund requests through review and second-person authorisation." },
  { icon: ArrowLeftRight, title: "Reconciliation", text: "Use stable payment references and settlement records to match collections with your own orders." },
  { icon: Webhook, title: "Webhook events", text: "Receive server-side payment lifecycle events through a separately configured integration." },
  { icon: ShieldCheck, title: "Access and controls", text: "Scope API credentials by environment and permission, with operational safeguards around money movement." },
];

const journey = [
  { step: "01", title: "Create a checkout", text: "Your server creates a payment request using an environment-scoped credential and idempotency key." },
  { step: "02", title: "Customer completes payment", text: "The customer is sent to the payment provider's hosted checkout experience." },
  { step: "03", title: "Remit verifies the event", text: "A signed provider webhook is verified against the original amount, currency and reference." },
  { step: "04", title: "Merchant ledger is updated", text: "A balanced ledger posting records the collection in the merchant's segregated balance." },
];

export default function MerchantPage() {
  return <>
    <div className="page-heading merchant-page-heading">
      <div><p className="admin-eyebrow">REMIT PAY · MERCHANT SERVICES</p><h2>Merchant workspace</h2><p>Payment acceptance, settlement visibility and financial operations in one place.</p></div>
      <span className="merchant-preview-state"><span /> Interface preview</span>
    </div>

    <section className="merchant-hero">
      <div className="merchant-hero-copy">
        <span className="merchant-kicker"><Store size={14}/> THE MERCHANT EXPERIENCE</span>
        <h3>Every payment. Accounted for.</h3>
        <p>Bring checkout, collections, reconciliation and refund governance together in a merchant-first workspace designed for growing businesses.</p>
        <div className="merchant-hero-actions">
          <Link className="btn btn-light" href="/developers">Explore developer tools <ArrowUpRight size={15}/></Link>
          <Link className="merchant-hero-link" href="/security">Security and controls</Link>
        </div>
      </div>
      <div className="merchant-hero-visual" aria-hidden="true">
        <div className="merchant-visual-ring merchant-ring-one"/><div className="merchant-visual-ring merchant-ring-two"/>
        <div className="merchant-visual-mark"><WalletCards size={32}/></div>
        <span>MERCHANT · SETTLEMENT · CONTROL</span>
      </div>
    </section>

    <section className="merchant-section">
      <div className="merchant-section-heading"><div><p className="admin-eyebrow">A CONNECTED WORKFLOW</p><h3>From checkout to reconciliation</h3><p>Each stage has a clear record and an auditable hand-off.</p></div><span className="merchant-section-tag">4-stage flow</span></div>
      <div className="merchant-journey">
        {journey.map((item, index) => <article className="merchant-journey-step" key={item.step}>
          <span className="merchant-step-number">{item.step}</span><div><h4>{item.title}</h4><p>{item.text}</p></div>{index < journey.length - 1 && <ArrowUpRight className="merchant-step-arrow" size={17}/>}
        </article>)}
      </div>
    </section>

    <section className="merchant-section">
      <div className="merchant-section-heading"><div><p className="admin-eyebrow">MERCHANT CAPABILITIES</p><h3>One workspace, six core capabilities</h3><p>Designed around the real operating needs of digital businesses.</p></div></div>
      <div className="merchant-capability-grid">
        {capabilities.map(({icon: Icon, title, text}) => <article className="card merchant-capability" key={title}><span className="merchant-capability-icon"><Icon size={19}/></span><div><h4>{title}</h4><p>{text}</p></div><ArrowUpRight size={15} className="merchant-capability-arrow"/></article>)}
      </div>
    </section>

    <section className="merchant-operations-grid">
      <article className="card merchant-ops-card"><span className="merchant-ops-icon"><FileCheck2 size={19}/></span><p className="admin-eyebrow">FINANCIAL OPERATIONS</p><h3>Settlement clarity</h3><p>Merchant balances and posted settlement records are available through the protected merchant API for eligible live credentials.</p><ul><li>Merchant-owned ledger accounts</li><li>Currency-level balance reporting</li><li>Settlement reference history</li></ul></article>
      <article className="card merchant-ops-card"><span className="merchant-ops-icon"><LockKeyhole size={19}/></span><p className="admin-eyebrow">REFUND GOVERNANCE</p><h3>Control before execution</h3><p>Refund requests support a controlled lifecycle with separate review and authorisation responsibilities.</p><ul><li>Merchant-scoped refund requests</li><li>Second-person authorisation</li><li>Provider execution remains separate</li></ul></article>
    </section>

    <section className="merchant-next-steps">
      <div className="merchant-next-icon"><Code2 size={21}/></div><div><p className="admin-eyebrow">BUILD WITH REMIT</p><h3>Connect your business systems</h3><p>Explore API integration patterns, credential environments and webhook design. Production access remains subject to merchant verification, partner readiness and approval.</p></div>
      <Link className="btn btn-primary" href="/developers">Developer Centre <ArrowUpRight size={15}/></Link>
    </section>

    <div className="merchant-safety"><ShieldCheck size={18}/><p><strong>Merchant funds are kept distinct.</strong> Collections post to merchant-specific ledger accounts and are not automatically transferred into an owner's personal wallet. A ledger settlement credit is not a bank payout. This interface is a product preview; no payment, refund or payout can be initiated here.</p></div>
    <div className="merchant-resource-links"><Link href="/business"><BookOpen size={14}/> Remit Business</Link><Link href="/institutional"><ArrowUpRight size={14}/> Institutional services</Link></div>
  </>;
}
