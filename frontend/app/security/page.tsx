import Link from "next/link";
import { ArrowRight, BellRing, CheckCircle2, Fingerprint, KeyRound, Laptop, LockKeyhole, ShieldAlert, ShieldCheck, Smartphone, UserRoundCheck } from "lucide-react";
import "./security-centre.css";

const protections = [
  { icon: Fingerprint, title: "Identity verification", description: "Verified identity is a foundation for account access and regulated financial activity.", status: "Backend verification applies" },
  { icon: KeyRound, title: "Multi-factor authentication", description: "An additional sign-in factor should protect access beyond a password.", status: "Integration pending" },
  { icon: Laptop, title: "Devices and sessions", description: "A trusted device register and session review help customers spot unfamiliar access.", status: "Integration pending" },
  { icon: ShieldAlert, title: "Transaction risk checks", description: "Risk signals, limits and review workflows should protect sensitive money movement.", status: "Service controls in progress" },
  { icon: BellRing, title: "Security notifications", description: "Important sign-in and account events should be communicated promptly.", status: "Integration pending" },
  { icon: UserRoundCheck, title: "Account recovery", description: "Recovery must verify identity and preserve an auditable record of sensitive changes.", status: "Controlled workflow planned" },
];

export default function SecurityPage() {
  return <>
    <div className="page-heading security-heading">
      <div><p className="admin-eyebrow">REMIT SHIELD · ACCOUNT PROTECTION</p><h2>Security Centre</h2><p>A clear view of the safeguards designed to protect your Remit account and activity.</p></div>
      <span className="security-preview-pill"><LockKeyhole size={14}/> Protection overview</span>
    </div>
    <section className="security-hero">
      <div className="security-hero-copy"><span className="security-kicker"><ShieldCheck size={14}/> SECURITY IS BUILT INTO REMIT</span><h3>Confidence starts with knowing how your account is protected.</h3><p>Review the security layers being assembled across identity, sign-in, devices, transaction monitoring and recovery. We clearly distinguish existing service controls from features still awaiting integration.</p><div className="security-hero-links"><Link href="/settings" className="btn btn-light">Account settings <ArrowRight size={15}/></Link><Link href="/transactions" className="security-inline-link">Review account activity</Link></div></div>
      <div className="security-hero-art" aria-hidden="true"><div className="security-ring security-ring-one"/><div className="security-ring security-ring-two"/><div className="security-shield"><ShieldCheck size={42}/></div><span>PROTECT · DETECT · RESPOND</span></div>
    </section>
    <section className="security-overview-grid">
      <article className="security-overview-card"><span className="security-overview-icon"><LockKeyhole size={18}/></span><div><strong>Account access</strong><p>Use the supported sign-in and identity services. Additional controls are not yet configurable here.</p></div></article>
      <article className="security-overview-card"><span className="security-overview-icon"><Smartphone size={18}/></span><div><strong>Device awareness</strong><p>Device inventory and remote session revocation require the identity integration to be enabled.</p></div></article>
      <article className="security-overview-card"><span className="security-overview-icon"><ShieldAlert size={18}/></span><div><strong>Money movement</strong><p>Financial actions must remain subject to backend authorization, risk checks and ledger controls.</p></div></article>
    </section>
    <div className="security-section-heading"><div><p className="admin-eyebrow">PROTECTION LAYERS</p><h3>Security capabilities</h3><p>What each layer is responsible for, and where its integration stands.</p></div><span className="security-count">6 protection areas</span></div>
    <section className="security-capability-grid">{protections.map((item) => { const Icon = item.icon; return <article className="card security-capability" key={item.title}><span className="security-capability-icon"><Icon size={19}/></span><div className="security-capability-copy"><h4>{item.title}</h4><p>{item.description}</p><span className="security-capability-state">{item.status}</span></div></article>; })}</section>
    <section className="security-principles"><div className="security-principles-icon"><CheckCircle2 size={20}/></div><div><strong>Financial safety is enforced by services, not screen design.</strong><p>This page is an informational security overview. It does not enable MFA, change passwords, register devices, revoke sessions, alter limits or initiate account recovery. Sensitive financial actions must continue to be enforced by verified backend services and auditable controls.</p></div></section>
    <p className="demo-notice">Security Centre experience preview. Some capabilities require additional identity, notification and risk-service integrations before they can be used by customers.</p>
  </>;
}
