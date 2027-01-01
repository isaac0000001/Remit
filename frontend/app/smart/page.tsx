import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "INTELLIGENCE & ROUTING",
  title: "Remit Smart",
  subtitle: "Smarter insights and routing to help customers make informed decisions.",
  status: "UI preview",
  description: "A decision-support layer for cost, speed, reliability and financial clarity.",
  capabilities: [
    { title: "SmartRoute", description: "Compare eligible payment routes using total cost, speed and provider health." },
    { title: "Money insights", description: "Summarise spending and cash-flow patterns from authorised account data." },
    { title: "Rate alerts", description: "Track selected currency pairs when verified market data is connected." },
    { title: "AI assistance", description: "Get help understanding Remit products, transactions and next steps." },
  ],
  safeguards: "AI may explain and prepare actions, but it cannot bypass compliance, approve itself or independently move customer funds.",
};

export default function Page() { return <ProductPreview config={config} />; }
