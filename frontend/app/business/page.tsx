import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "BUSINESS BANKING",
  title: "Remit Business",
  subtitle: "A financial workspace for companies, teams and growing organisations.",
  status: "UI preview",
  description: "One business account. Clear control over the money that moves your organisation.",
  capabilities: [
    { title: "Multi-user access", description: "Give finance, operations and leadership teams appropriate roles and permissions." },
    { title: "Approvals and controls", description: "Set maker-checker approvals for sensitive payments and account actions." },
    { title: "Payouts and payroll", description: "Prepare supplier payments, staff payouts and payroll batches in one workspace." },
    { title: "Reporting and reconciliation", description: "Track activity, export statements and reconcile business cash flow." },
  ],
  safeguards: "Business funds remain separate from personal customer wallets. Payment execution will require verified KYB, approved banking partners, limits and auditable authorisation.",
};

export default function Page() { return <ProductPreview config={config} />; }
