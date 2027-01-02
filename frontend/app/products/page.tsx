"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowUpRight, BriefcaseBusiness, Code2, CreditCard, FileText, HeartHandshake, Landmark, LockKeyhole, Network, ReceiptText, Route, Search, ShieldCheck, Sparkles, Wallet, X } from "lucide-react";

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

const categories = ["All products", ...groups.map(group => group.title)];

export default function ProductsPage() {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("All products");
  const filtered = useMemo(() => groups.map(group => ({ ...group, items: group.items.filter(item => {
    const matchesCategory = category === "All products" || category === group.title;
    const term = query.trim().toLowerCase();
    return matchesCategory && (!term || [item.name, item.text, item.state, group.title].some(value => value.toLowerCase().includes(term)));
  }) })).filter(group => group.items.length), [category, query]);
  const count = filtered.reduce((total, group) => total + group.items.length, 0);
  return <>
    <div className="page-heading"><div><p className="admin-eyebrow">THE REMIT ECOSYSTEM</p><h2>Explore Remit</h2><p>A connected financial platform, with a dedicated experience for every product.</p></div></div>
    <section className="products-intro"><div><span>ONE GLOBAL FINANCIAL PLATFORM</span><h3>More than moving money.</h3><p>From personal finance to merchant payments, business operations and institutional connectivity, explore the products being brought together under Remit.</p></div><div className="products-intro-mark"><Route size={35}/></div></section>
    <section className="product-discovery" aria-label="Find a Remit product"><div className="product-search"><Search size={17}/><input value={query} onChange={event=>setQuery(event.target.value)} placeholder="Search products, services or capabilities" aria-label="Search Remit products"/>{query && <button type="button" onClick={()=>setQuery("")} aria-label="Clear search"><X size={15}/></button>}</div><div className="product-filter-row" role="group" aria-label="Filter products by category">{categories.map(item=><button type="button" key={item} className={category===item?"product-filter active":"product-filter"} aria-pressed={category===item} onClick={()=>setCategory(item)}>{item}</button>)}</div><p className="product-result-count">{count} {count===1?"product":"products"} {query.trim()||category!=="All products"?"found":"in the Remit ecosystem"}</p></section>
    {filtered.length ? filtered.map(group=><section className="product-directory-section" key={group.title}><div className="product-section-heading"><h3>{group.title}</h3><span className="wallet-count">{group.items.length} products</span></div><div className="product-directory-grid">{group.items.map(item=>{const Icon=item.icon;return <Link href={item.href} className="product-directory-card" key={item.href}><span className="product-directory-icon"><Icon size={20}/></span><span className="product-directory-copy"><strong>{item.name}</strong><small>{item.text}</small><em>{item.state}</em></span><ArrowUpRight className="product-directory-arrow" size={17}/></Link>})}</div></section>) : <section className="product-empty"><Search size={22}/><h3>No matching products</h3><p>Try another search term or view all Remit products.</p><button type="button" onClick={()=>{setQuery("");setCategory("All products")}}>Clear filters</button></section>}
    <div className="product-safeguard"><LockKeyhole size={19}/><div><strong>One consistent standard of trust</strong><p>Every product is designed around clear permissions, transparent pricing, segregated funds where required, ledger integrity and auditable controls.</p></div></div>
    <p className="demo-notice">These pages present the Remit product direction and interface previews. Product availability varies; a preview is not an active financial service.</p>
  </>;
}
