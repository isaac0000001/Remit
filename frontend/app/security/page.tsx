import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "ACCOUNT PROTECTION",
  title: "Security Centre",
  subtitle: "A central place to protect your identity, account and money.",
  status: "UI preview",
  description: "See the security controls that should protect every Remit relationship.",
  capabilities: [
    { title: "Sign-in protection", description: "Review multi-factor authentication and secure recovery options when enabled." },
    { title: "Devices and sessions", description: "View active sessions and revoke access through supported identity services." },
    { title: "Transaction protection", description: "Understand limits, trusted recipients and suspicious activity reporting." },
    { title: "Account recovery", description: "Follow controlled recovery steps with identity verification and audit records." },
  ],
  safeguards: "Security settings shown here are a product preview; no MFA, device or session setting is changed from this page yet.",
};

export default function Page() { return <ProductPreview config={config} />; }
