import Link from "next/link";
import { ArrowUpRight, BriefcaseBusiness, Code2, CreditCard, FileText, HeartHandshake, Landmark, LockKeyhole, Network, ReceiptText, Route, ShieldCheck, Sparkles, Wallet } from "lucide-react";

const groups = [
  { title: "Personal finance", items: [
    { href: "/request", name: "Remit Request", text: "Request money with clear payer approval.", icon: ReceiptText, state: "UI preview" },
    { href: "/family", name: "Remit Family", text: "Plan family support and allowances.", icon: HeartHandshake, state: "UI preview" },
    { href: "/vault", name: "Remit Vault", text: "Organise money around savings goals.", icon: Wallet, state: "UI preview" },
    { href: "/cards", name: "Remit Cards", text: "Manage card controls and spending.", icon: CreditCard, state: "Partner pending" },
  ]},
  { title: "Business & commerce", items: [
    { href: "/business", name: "Remit Business", text: "Business accounts, teams and approvals.", icon: BriefcaseBusiness, state: "UI preview" },
    { href: "/merchant", name: "Remit Pay", text: "Merchant checkout, settlement and refunds.", icon: Landmark, state: "In development" },
    { href: "/payroll", name: "Remit Payroll", text: "Prepare and govern team payments.", icon: Network, state: "UI preview" },
    { href: "/invoices", name: "Remit Invoice", text: "Create invoices and track collections.", icon: FileText, state: "UI preview" },
  ]},
  { title: "Platform & intelligence", items: [
    { href: "/developers", name: "Developer Centre", text: "APIs, webhooks and sandbox tools.", icon: Code2, state: "UI preview" },
    { href: "/institutional", name: "Remit Institutional", text: "Financial infrastructure for partners.", icon: Landmark, state: "UI preview" },
    { href: "/smart", name: "Remit Smart", text: "Insights and intelligent route selection.", icon: Sparkles, state: "UI preview" },
    { href: "/security", name: "Security Centre", text: "Identity, device and transaction protection.", icon: ShieldCheck, state: "UI preview" },
  ]},
];

export default function ProductsPage() {
  return <>
    <div className="page-heading"><div><p className="admin-eyebrow">THE REMIT ECOSYSTEM</p><h2>Explore Remit</h2><p>A connected financial platform, with a dedicated experience for every product.</p></div></div>
    <section className="products-intro"><div><span>ONE GLOBAL FINANCIAL PLATFORM</span><h3>More than moving money.</h3><p>From personal finance to merchant payments, business operations and institutional connectivity, explore the products being brought together under Remit.</p></div><div className="products-intro-mark"><Route size={35}/></div></section>
    {groups.map(group=><section className="product-directory-section" key={group.title}><div className="product-section-heading"><h3>{group.title}</h3><span className="wallet-count">{group.items.length} products</span></div><div className="product-directory-grid">{group.items.map(item=><Link href={item.href} className="product-directory-card" key={item.href}><span className="product-directory-icon"><item.icon size={20}/></span><span className="product-directory-copy"><strong>{item.name}</strong><small>{item.text}</small><em>{item.state}</em></span><ArrowUpRight className="product-directory-arrow" size={17}/></Link>)}</div></section>)}
    <div className="product-safeguard"><LockKeyhole size={19}/><div><strong>One consistent standard of trust</strong><p>Every product is designed around clear permissions, transparent pricing, segregated funds where required, ledger integrity and auditable controls.</p></div></div>
    <p className="demo-notice">These pages present the Remit product direction and interface previews. Product availability varies; a preview is not an active financial service.</p>
  </>;
}
