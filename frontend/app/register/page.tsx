"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { apiRequest } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({ first_name: "", last_name: "", email: "", password: "", phone_number: "", country: "NG" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  function update(field: keyof typeof form, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await apiRequest("/auth/register", {
        method: "POST",
        body: JSON.stringify({ ...form, phone_number: form.phone_number || null }),
      }, false);
      router.push("/login?registered=1");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create account.");
    } finally {
      setBusy(false);
    }
  }
  return <section className="card content-card auth-card">
    <h2>Create your REMIT account</h2>
    <p className="muted">Enter your details to register.</p>
    <form className="auth-form" onSubmit={submit}>
      <label htmlFor="first-name">First name</label><input id="first-name" required minLength={2} value={form.first_name} onChange={(e) => update("first_name", e.target.value)} />
      <label htmlFor="last-name">Last name</label><input id="last-name" required minLength={2} value={form.last_name} onChange={(e) => update("last_name", e.target.value)} />
      <label htmlFor="register-email">Email address</label><input id="register-email" type="email" required autoComplete="email" value={form.email} onChange={(e) => update("email", e.target.value)} />
      <label htmlFor="register-phone">Phone number (optional)</label><input id="register-phone" type="tel" value={form.phone_number} onChange={(e) => update("phone_number", e.target.value)} />
      <label htmlFor="register-country">Country code (2 letters)</label><input id="register-country" required minLength={2} maxLength={2} value={form.country} onChange={(e) => update("country", e.target.value.toUpperCase())} />
      <label htmlFor="register-password">Password (at least 12 characters)</label><input id="register-password" type="password" required minLength={12} maxLength={128} autoComplete="new-password" value={form.password} onChange={(e) => update("password", e.target.value)} />
      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="send-button" disabled={busy}>{busy ? "Creating account…" : "Create account"}</button>
    </form>
    <p className="muted">Already registered? <Link href="/login">Sign in</Link></p>
    <p className="demo-notice">New accounts are created as pending. Registration does not approve KYC or enable money transfers.</p>
  </section>;
}
