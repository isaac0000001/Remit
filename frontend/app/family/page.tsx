import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "FAMILY FINANCE",
  title: "Remit Family",
  subtitle: "A safer way to organise family support and shared financial goals.",
  status: "UI preview",
  description: "Plan family transfers, allowances and support while keeping each person's account distinct.",
  capabilities: [
    { title: "Family members", description: "Invite and manage eligible family relationships with appropriate consent." },
    { title: "Allowances", description: "Plan recurring allowances and support schedules." },
    { title: "Spending visibility", description: "Provide age-appropriate controls and transparent activity where legally permitted." },
    { title: "Family goals", description: "Coordinate savings goals for education, travel and household needs." },
  ],
  safeguards: "Family access will require identity, consent, safeguarding and jurisdiction-specific eligibility checks.",
};

export default function Page() { return <ProductPreview config={config} />; }
