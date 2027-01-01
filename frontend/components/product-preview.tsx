import Link from "next/link";
import { ArrowUpRight, CheckCircle2, LockKeyhole, Sparkles } from "lucide-react";

export type ProductPreviewConfig = {
  eyebrow: string; title: string; subtitle: string; status: string;
  description: string; capabilities: { title: string; description: string }[];
  safeguards: string; backHref?: string;
};

export function ProductPreview({ config }: { config: ProductPreviewConfig }) {
  return <>
    <div className="page-heading product-page-heading">
      <div><p className="admin-eyebrow">{config.eyebrow}</p><h2>{config.title}</h2><p>{config.subtitle}</p></div>
      <span className="product-state">{config.status}</span>
    </div>
    <section className="product-hero">
      <div className="product-hero-copy"><span className="product-hero-kicker"><Sparkles size={14}/> THE REMIT ECOSYSTEM</span><h3>{config.description}</h3><p>Designed as a dedicated Remit experience with its own workflows, controls and activity history. This preview sets out the product experience before service integrations are enabled.</p><div className="product-hero-actions"><Link className="btn btn-light" href="/products">Explore all products <ArrowUpRight size={15}/></Link><Link className="product-inline-link" href="/security">Visit Security Centre</Link></div></div>
      <div className="product-hero-art" aria-hidden="true"><div className="product-orbit orbit-one"/><div className="product-orbit orbit-two"/><div className="product-hero-symbol"><LockKeyhole size={34}/></div><span className="product-art-caption">ONE PLATFORM · MANY POSSIBILITIES</span></div>
    </section>
    <div className="product-section-heading"><div><p className="admin-eyebrow">PRODUCT CAPABILITIES</p><h3>What this experience brings together</h3></div><span className="wallet-count">{config.capabilities.length} capabilities</span></div>
    <section className="product-capability-grid">{config.capabilities.map((item,index)=><article className="card product-capability" key={item.title}><span className="capability-number">{String(index+1).padStart(2,"0")}</span><div><h4>{item.title}</h4><p>{item.description}</p></div><CheckCircle2 size={17}/></article>)}</section>
    <section className="product-safeguard"><LockKeyhole size={19}/><div><strong>Built with financial controls in mind</strong><p>{config.safeguards}</p></div></section>
    <p className="demo-notice">Product interface preview only. This service is not yet enabled for live transactions. No funds are collected, transferred or converted from this page.</p>
  </>;
}
