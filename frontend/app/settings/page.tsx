import Link from "next/link";
import { ArrowRight, Bell, CircleHelp, Fingerprint, LockKeyhole, ShieldCheck, UserRound, Wallet } from "lucide-react";
import "./settings-hub.css";

const sections = [
  { href: "/security", icon: ShieldCheck, title: "Security Centre", description: "Explore account protection, sign-in safeguards, devices and recovery controls.", state: "Security preview" },
  { href: "/products", icon: UserRound, title: "Profile and identity", description: "Review the identity and account capabilities planned for your Remit profile.", state: "Integration pending" },
  { href: "/transactions", icon: Bell, title: "Activity and alerts", description: "Review your available transaction history. Notification preferences are not connected yet.", state: "Activity available" },
  { href: "/wallet", icon: Wallet, title: "Wallet preferences", description: "View your currency accounts and ledger-backed balances.", state: "Wallet view available" },
];

export default function SettingsPage() {
  return <>
    <div className="page-heading settings-hub-heading"><div><p className="admin-eyebrow">ACCOUNT CONTROL</p><h2>Settings & preferences</h2><p>Your account controls, security information and financial preferences in one place.</p></div><span className="settings-hub-status"><LockKeyhole size={14}/> Account controls</span></div>
    <section className="settings-hub-hero"><div><span>YOUR REMIT PROFILE</span><h3>Control your account with confidence.</h3><p>Explore the account settings and protection features available across the Remit experience. Features that require additional identity or security integrations are clearly identified.</p></div><div className="settings-hub-hero-icon"><Fingerprint size={34}/></div></section>
    <section className="settings-hub-section"><div className="settings-hub-section-title"><div><p className="admin-eyebrow">PREFERENCES</p><h3>Account settings</h3></div><span>4 areas</span></div><div className="settings-hub-grid">{sections.map((section) => { const Icon = section.icon; return <Link href={section.href} className="settings-hub-card" key={section.href}><span className="settings-hub-icon"><Icon size={19}/></span><span className="settings-hub-card-copy"><strong>{section.title}</strong><small>{section.description}</small><em>{section.state}</em></span><ArrowRight className="settings-hub-arrow" size={17}/></Link>; })}</div></section>
    <section className="settings-hub-note"><ShieldCheck size={19}/><div><strong>Security and account changes</strong><p>This page is a navigation hub, not a control panel. It does not change passwords, MFA, devices, sessions, personal details or notification settings. Those actions will be enabled only when the relevant verified backend services are connected.</p></div></section>
    <section className="settings-hub-help"><CircleHelp size={18}/><div><strong>Need to review your money?</strong><p>Your wallet balances and recent activity remain available from their dedicated pages.</p><div><Link href="/wallet">Open Global Wallet <ArrowRight size={13}/></Link><Link href="/transactions">View transactions <ArrowRight size={13}/></Link></div></div></section>
  </>;
}
