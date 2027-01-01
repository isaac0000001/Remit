import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "SAVINGS & GOALS",
  title: "Remit Vault",
  subtitle: "Organise money around goals, planned expenses and future needs.",
  status: "UI preview",
  description: "A structured space to set aside money and track progress towards personal goals.",
  capabilities: [
    { title: "Goal spaces", description: "Create named goals for travel, education, projects and planned purchases." },
    { title: "Scheduled contributions", description: "Plan recurring contributions where supported by eligible funding rails." },
    { title: "Progress tracking", description: "See target amounts, contributions and milestones over time." },
    { title: "Access controls", description: "Understand withdrawal rules and any applicable product conditions." },
  ],
  safeguards: "Vault balances will only be represented when backed by actual ledger accounts and clearly disclosed product terms.",
};

export default function Page() { return <ProductPreview config={config} />; }
