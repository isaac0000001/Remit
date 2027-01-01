import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "PERSON-TO-PERSON",
  title: "Remit Request",
  subtitle: "Make it simple to request money from another Remit customer.",
  status: "UI preview",
  description: "Send a clear payment request with an amount, purpose and trackable status.",
  capabilities: [
    { title: "Request by Remit ID", description: "Address a request to a verified Remit customer identity." },
    { title: "Clear request details", description: "Include currency, amount, note and expiry information." },
    { title: "Status tracking", description: "See pending, paid, declined and expired requests." },
    { title: "Customer protection", description: "Require payer confirmation before any wallet is debited." },
  ],
  safeguards: "A request is not a debit instruction. The recipient must explicitly review and approve any payment through an eligible ledger-backed flow.",
};

export default function Page() { return <ProductPreview config={config} />; }
