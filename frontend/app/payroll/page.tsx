import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "PAYROLL & TEAM PAYMENTS",
  title: "Remit Payroll",
  subtitle: "Prepare, approve and track payroll and bulk team payments.",
  status: "UI preview",
  description: "A controlled payroll workflow for businesses paying distributed teams.",
  capabilities: [
    { title: "Employee records", description: "Maintain beneficiary and employee payment details with appropriate access." },
    { title: "Payroll batches", description: "Prepare payroll files and validate totals before approval." },
    { title: "Approval workflow", description: "Separate preparation, review and authorisation responsibilities." },
    { title: "Payment reporting", description: "Track batch status and reconcile completed payroll activity." },
  ],
  safeguards: "Payroll execution remains unavailable until employer verification, funding, payment rails and approval controls are enabled.",
};

export default function Page() { return <ProductPreview config={config} />; }
