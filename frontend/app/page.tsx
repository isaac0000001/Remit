import Link from "next/link";
import { ArrowDownLeft, ArrowUpRight, Send, Wallet } from "lucide-react";

const transactions = [
  { name: "Transfer to Nigeria", date: "Demo transaction", amount: "-$250.00", status: "Processing", incoming: false },
  { name: "Wallet funding", date: "Demo transaction", amount: "+$500.00", status: "Completed", incoming: true },
  { name: "Transfer to London", date: "Demo transaction", amount: "-$120.00", status: "Completed", incoming: false },
];

export default function HomePage() {
  return (
    <>
      <div className="page-heading">
        <div><h2>Dashboard</h2><p>Here is an overview of your REMIT account.</p></div>
      </div>
      <section className="grid">
        <div className="card balance-card">
          <p className="muted">Total wallet balance</p>
          <div className="balance">$12,450.00</div>
          <p className="muted">Illustrative demo balance — not a real account balance.</p>
          <div className="balance-actions">
            <Link className="btn btn-primary" href="/wallet"><Wallet size={15} /> View Wallet</Link>
            <Link className="btn btn-light" href="/send"><Send size={15} /> Send Money</Link>
          </div>
        </div>
        <div className="card">
          <h2 className="section-title">Quick links</h2>
          <Link className="quick-link" href="/send"><Send size={18} /> Send money <span>→</span></Link>
          <Link className="quick-link" href="/transactions"><ArrowLeftRightIcon /> View transactions <span>→</span></Link>
          <Link className="quick-link" href="/rates"><GlobeIcon /> Check exchange rates <span>→</span></Link>
        </div>
      </section>
      <section className="card transactions">
        <div className="section-heading"><h2 className="section-title">Recent transactions</h2><Link href="/transactions">View all</Link></div>
        {transactions.map((item) => {
          const Icon = item.incoming ? ArrowDownLeft : ArrowUpRight;
          return <div className="transaction" key={item.name}>
            <div className="transaction-left"><div className="transaction-icon"><Icon size={19} /></div><div><p className="transaction-name">{item.name}</p><p className="transaction-date">{item.date}</p></div></div>
            <div className="transaction-right"><p className="transaction-amount">{item.amount}</p><span className="status">{item.status}</span></div>
          </div>;
        })}
        <p className="demo-notice">DEMO ENVIRONMENT: These sample entries are illustrative only. No money has been moved and no payment provider is connected.</p>
      </section>
    </>
  );
}

function ArrowLeftRightIcon() {
  return <span aria-hidden="true">↔</span>;
}
function GlobeIcon() {
  return <span aria-hidden="true">◎</span>;
}
