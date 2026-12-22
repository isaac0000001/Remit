import { ArrowDownLeft, ArrowUpRight } from "lucide-react";

const items = [
  { name: "Transfer to Nigeria", date: "Demo entry · Today", amount: "-$250.00", status: "Processing", incoming: false },
  { name: "Wallet funding", date: "Demo entry · Yesterday", amount: "+$500.00", status: "Completed", incoming: true },
  { name: "Transfer to London", date: "Demo entry · Sample", amount: "-$120.00", status: "Completed", incoming: false },
];

export default function TransactionsPage() {
  return <>
    <div className="page-heading"><div><h2>Transactions</h2><p>Review your transfer and wallet activity.</p></div></div>
    <section className="card content-card"><h3 className="section-title">Transaction history</h3>
      {items.map((item) => { const Icon = item.incoming ? ArrowDownLeft : ArrowUpRight; return <div className="transaction" key={item.name}><div className="transaction-left"><div className="transaction-icon"><Icon size={19} /></div><div><p className="transaction-name">{item.name}</p><p className="transaction-date">{item.date}</p></div></div><div className="transaction-right"><p className="transaction-amount">{item.amount}</p><span className="status">{item.status}</span></div></div>; })}
      <p className="demo-notice">These are sample transactions for the interface preview, not customer account records.</p>
    </section>
  </>;
}
