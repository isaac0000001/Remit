import { ProductPreview, type ProductPreviewConfig } from "@/components/product-preview";

const config: ProductPreviewConfig = {
  eyebrow: "BILLING & COLLECTIONS",
  title: "Remit Invoice",
  subtitle: "Create professional invoices and track what customers owe.",
  status: "UI preview",
  description: "Bring invoice creation, payment status and reconciliation into one workflow.",
  capabilities: [
    { title: "Invoice creation", description: "Prepare branded invoices with due dates and itemised line entries." },
    { title: "Payment tracking", description: "See issued, viewed, paid and overdue invoice states." },
    { title: "Customer records", description: "Organise billing contacts and invoice history." },
    { title: "Reconciliation", description: "Match incoming payments to invoice references." },
  ],
  safeguards: "Invoice payment collection will only be enabled through approved merchant payment services and verified settlement.",
};

export default function Page() { return <ProductPreview config={config} />; }
