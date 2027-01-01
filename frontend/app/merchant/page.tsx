import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "MERCHANT SERVICES",
  title: "Remit Pay",
  subtitle: "Accept payments and manage settlement through one merchant workspace.",
  status: "UI preview",
  description: "A modern payment experience for digital businesses, merchants and platforms.",
  capabilities: [
    { title: "Checkout and payment links", description: "Create secure checkout journeys and share payment links with customers." },
    { title: "Settlement visibility", description: "See merchant balances, settlement entries and payout readiness separately from personal funds." },
    { title: "Refund governance", description: "Track refund requests, review decisions and second-person authorisation." },
    { title: "Developer integration", description: "Connect payment APIs, signed webhooks and reconciliation references." },
  ],
  safeguards: "Merchant collections remain in segregated merchant ledger accounts and never become personal wallet deposits automatically.",
};

export default function Page() { return <ProductPreview config={config} />; }
