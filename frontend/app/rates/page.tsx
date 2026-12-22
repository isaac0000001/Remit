const rows = [{ pair: "USD / NGN", value: "₦1,450.00" }, { pair: "USD / EUR", value: "€0.92" }, { pair: "USD / GBP", value: "£0.79" }];

export default function RatesPage() {
  return <>
    <div className="page-heading"><div><h2>Exchange Rates</h2><p>Review sample currency conversion rates.</p></div></div>
    <section className="card content-card"><h3 className="section-title">Indicative rates</h3><div className="rates-table">{rows.map((row) => <div className="rate-row" key={row.pair}><span>{row.pair}</span><strong className="rate-value">{row.value}</strong></div>)}</div><p className="demo-notice">These are illustrative sample values, not live or executable exchange rates. Final rates and fees must be provided by an approved provider before any transfer.</p></section>
  </>;
}
