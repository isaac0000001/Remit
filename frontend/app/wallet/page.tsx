import Link from "next/link";
import { Plus, Send, Wallet as WalletIcon } from "lucide-react";

export default function WalletPage() {
  return <>
    <div className="page-heading"><div><h2>Wallet</h2><p>View your wallet and funding options.</p></div></div>
    <section className="card balance-card wallet-balance"><WalletIcon size={25} /><p className="muted">Total wallet balance</p><div className="balance">$12,450.00</div><p className="muted">Illustrative demo balance — not connected to a real account.</p></section>
    <section className="card content-card"><h3 className="section-title">Wallet actions</h3><div className="wallet-actions"><div><Plus size={20} /><strong>Add money</strong><p>Deposits are not enabled yet.</p></div><div><Send size={20} /><strong>Send money</strong><p>Transfer initiation is not enabled yet.</p></div></div><Link className="btn btn-primary wallet-send-link" href="/send">Go to Send Money</Link><p className="demo-notice">DEMO ENVIRONMENT: No deposits, withdrawals or transfers can be made from this wallet preview.</p></section>
  </>;
}
