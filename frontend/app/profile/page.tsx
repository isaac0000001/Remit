import Link from "next/link";
import { ArrowLeft, ArrowRight, BadgeCheck, FileCheck2, Fingerprint, LockKeyhole, ShieldCheck, UserRound } from "lucide-react";
import "./profile.css";

const stages = [
  { icon: UserRound, title: "Personal details", text: "Your name and contact information will be managed through the verified account profile service.", status: "Profile service pending" },
  { icon: FileCheck2, title: "Identity verification", text: "Identity documents and verification outcomes will appear here when the approved KYC provider is connected.", status: "Verification integration pending" },
  { icon: BadgeCheck, title: "Account status", text: "Account eligibility and any required actions will be shown from the authoritative account service.", status: "Live status not connected" },
];

export default function ProfilePage() {
  return <>
    <div className="page-heading profile-heading"><div><p className="admin-eyebrow">ACCOUNT IDENTITY</p><h2>Profile & identity</h2><p>A clear view of the information and verification that support your Remit account.</p></div><Link href="/settings" className="profile-back"><ArrowLeft size={14}/> Settings</Link></div>
    <section className="profile-hero"><div className="profile-hero-icon"><Fingerprint size={30}/></div><div><span>YOUR ACCOUNT PROFILE</span><h3>Your identity. Your financial access.</h3><p>Remit is designed to make account information, verification requirements and access status easy to understand. Verified details will be displayed here when the relevant account services are connected.</p></div></section>
    <section className="profile-section"><div className="profile-section-heading"><div><p className="admin-eyebrow">PROFILE OVERVIEW</p><h3>Identity and account records</h3></div><span>3 areas</span></div><div className="profile-stage-list">{stages.map((stage) => { const Icon=stage.icon; return <article className="profile-stage" key={stage.title}><span className="profile-stage-icon"><Icon size={19}/></span><div className="profile-stage-copy"><h4>{stage.title}</h4><p>{stage.text}</p><span>{stage.status}</span></div><LockKeyhole className="profile-stage-lock" size={17}/></article>; })}</div></section>
    <section className="profile-trust"><ShieldCheck size={20}/><div><strong>Identity information is protected</strong><p>Profile edits, document uploads and verification decisions must be handled by authenticated services with appropriate access controls and audit records. This page does not collect or change personal information.</p></div></section>
    <section className="profile-next"><div><strong>Review your account protection</strong><p>Visit the Security Centre for an overview of sign-in safeguards and account recovery.</p></div><Link href="/security">Open Security Centre <ArrowRight size={14}/></Link></section>
  </>;
}
