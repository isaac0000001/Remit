import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "PLATFORM & API",
  title: "Developer Centre",
  subtitle: "Build payment and financial workflows on top of Remit infrastructure.",
  status: "UI preview",
  description: "A developer workspace for integration, testing and operational visibility.",
  capabilities: [
    { title: "API credentials", description: "Manage environment-scoped keys and permissions when credential management is enabled." },
    { title: "API documentation", description: "Explore endpoint references, request examples and integration guidance." },
    { title: "Webhooks", description: "Configure signed event delivery, retry visibility and endpoint health." },
    { title: "Sandbox tools", description: "Test integration behaviour using isolated non-production credentials and data." },
  ],
  safeguards: "Live credentials will only be issued after business verification, permissions review and production readiness checks.",
};

export default function Page() { return <ProductPreview config={config} />; }
