import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "CARDS & SPENDING",
  title: "Remit Cards",
  subtitle: "A connected card experience for global spending and account control.",
  status: "UI preview",
  description: "Manage virtual and physical card experiences from a single secure place.",
  capabilities: [
    { title: "Virtual cards", description: "Create controlled online spending experiences through an approved issuer." },
    { title: "Physical cards", description: "Manage card delivery and lifecycle when supported in eligible markets." },
    { title: "Controls", description: "Set spending limits, merchant controls and freeze or unfreeze actions." },
    { title: "Card activity", description: "Review authorisations, declined payments and posted card transactions." },
  ],
  safeguards: "Card issuance and authorisation will be provided only through approved issuing and processing partners in supported jurisdictions.",
};

export default function Page() { return <ProductPreview config={config} />; }
