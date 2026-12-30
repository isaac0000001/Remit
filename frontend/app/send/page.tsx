"use client";

import Link from "next/link";
import { ArrowLeftRight, ShieldCheck } from "lucide-react";

export default function SendPage() {
  return (
    <>
      <div className="page-heading">
        <div>
          <h2>Send Money</h2>
          <p>International transfers, with clear pricing before you confirm.</p>
        </div>
      </div>

      <section className="card content-card">
        <div className="empty-state">
          <ArrowLeftRight size={30} />
          <h3 className="section-title">Transfer service is being prepared</h3>
          <p>
            Remit is preparing its first approved transfer corridor to Nigeria.
            Transfer initiation is not available yet.
          </p>
        </div>

        <div className="estimate-box">
          <p className="muted">Live exchange rate</p>
          <h2>Not available</h2>
          <p className="muted">
            We do not display estimated conversion amounts until a trusted FX
            provider is connected and a time-limited quote can be retrieved.
            No indicative or manually entered rate is used.
          </p>
        </div>

        <div className="wallet-actions">
          <div>
            <ShieldCheck size={20} />
            <strong>Protected by launch controls</strong>
            <p>
              No funds will be collected or transferred from this page while
              payout partners, compliance checks and settlement controls are
              being completed.
            </p>
          </div>
        </div>

        <p className="demo-notice" role="status">
          Transfers are currently unavailable. This page does not create a
          payment, debit a wallet or submit a payout.
        </p>

        <Link className="btn btn-light wallet-send-link" href="/transactions">
          View transfer history
        </Link>
      </section>
    </>
  );
}
