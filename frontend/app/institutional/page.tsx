import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "INSTITUTIONAL SERVICES",
  title: "Remit Institutional",
  subtitle: "Infrastructure for banks, fintechs and regulated financial partners.",
  status: "UI preview",
  description: "Connect financial institutions to cross-border collections, payouts and settlement services.",
  capabilities: [
    { title: "Partner connectivity", description: "Explore corridor, rail and provider integration options." },
    { title: "Treasury and liquidity", description: "Coordinate funding, liquidity visibility and settlement planning." },
    { title: "Reconciliation", description: "Match transaction references, settlement files and ledger activity." },
    { title: "Governance", description: "Support institutional roles, approvals, audit and operational reporting." },
  ],
  safeguards: "Institutional connectivity requires due diligence, contractual approval, regulatory permissions and tested settlement arrangements.",
};

export default function Page() { return <ProductPreview config={config} />; }
