"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Eye, EyeOff, Globe2, ShieldCheck } from "lucide-react";
import { apiRequest } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({ first_name: "", last_name: "", email: "", password: "", phone_number: "", country: "NG" });
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  function update(field: keyof typeof form, value: string) {
    setForm((current) => ({ ...current, [field]: field === "country" ? value.toUpperCase() : value }));
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (form.password !== confirmPassword) {
      setError("Your passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await apiRequest("/auth/register", {
        method: "POST",
        body: JSON.stringify({ ...form, first_name: form.first_name.trim(), last_name: form.last_name.trim(), email: form.email.trim(), phone_number: form.phone_number.trim() || null }),
      }, false);
      router.push("/login?registered=1");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create your account. Please try again.");
    } finally {
      setBusy(false);
    }
  }
  return <section className="auth-layout auth-layout-register">
    <div className="auth-story">
      <Link href="/" className="auth-brand" aria-label="REMIT home"><span>R</span> REMIT<span className="auth-brand-dot">.</span></Link>
      <div className="auth-story-copy">
        <span className="auth-eyebrow"><Globe2 size={14} /> YOUR NEXT CHAPTER STARTS HERE</span>
        <h2>Make room for a more <em>connected</em> financial life.</h2>
        <p>Create your Remit profile to get started. Your account status and access are subject to the required verification and approval processes.</p>
      </div>
      <div className="auth-story-foot"><ShieldCheck size={17} /><span>Built around trust<br /><small>Registration does not bypass identity or compliance checks.</small></span></div>
    </div>
    <div className="auth-panel">
      <div className="auth-panel-top"><span>GET STARTED</span><span>PERSONAL ACCOUNT</span></div>
      <div className="auth-heading"><h1>Create your account</h1><p>Tell us a little about yourself to begin.</p></div>
      <form className="auth-form auth-form-modern" onSubmit={submit}>
        <div className="auth-two-fields">
          <div className="auth-field"><label htmlFor="first-name">First name</label><input id="first-name" autoComplete="given-name" required minLength={2} value={form.first_name} onChange={(e) => update("first_name", e.target.value)} placeholder="First name" /></div>
          <div className="auth-field"><label htmlFor="last-name">Last name</label><input id="last-name" autoComplete="family-name" required minLength={2} value={form.last_name} onChange={(e) => update("last_name", e.target.value)} placeholder="Last name" /></div>
        </div>
        <div className="auth-field"><label htmlFor="register-email">Email address</label><input id="register-email" type="email" required autoComplete="email" inputMode="email" value={form.email} onChange={(e) => update("email", e.target.value)} placeholder="you@example.com" /></div>
        <div className="auth-two-fields">
          <div className="auth-field"><label htmlFor="register-phone">Phone number <span>(optional)</span></label><input id="register-phone" type="tel" autoComplete="tel" value={form.phone_number} onChange={(e) => update("phone_number", e.target.value)} placeholder="+234…" /></div>
          <div className="auth-field"><label htmlFor="register-country">Country code</label><input id="register-country" required minLength={2} maxLength={2} pattern="[A-Za-z]{2}" autoComplete="country" value={form.country} onChange={(e) => update("country", e.target.value)} placeholder="NG" /></div>
        </div>
        <div className="auth-field"><label htmlFor="register-password">Create password</label><div className="auth-password-wrap"><input id="register-password" type={showPassword ? "text" : "password"} required minLength={12} maxLength={128} autoComplete="new-password" value={form.password} onChange={(e) => update("password", e.target.value)} placeholder="At least 12 characters" /><button type="button" className="auth-password-toggle" onClick={() => setShowPassword((value) => !value)} aria-label={showPassword ? "Hide password" : "Show password"}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></div><small className="auth-field-hint">Use at least 12 characters.</small></div>
        <div className="auth-field"><label htmlFor="confirm-password">Confirm password</label><input id="confirm-password" type={showPassword ? "text" : "password"} required minLength={12} maxLength={128} autoComplete="new-password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} placeholder="Enter your password again" /></div>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="auth-submit" disabled={busy}>{busy ? "Creating account…" : <>Create account <ArrowRight size={17} /></>}</button>
      </form>
      <p className="auth-switch">Already have an account? <Link href="/login">Sign in <ArrowRight size={14} /></Link></p>
      <div className="auth-security-note"><ShieldCheck size={16} /><p>New accounts are created with pending status. Registration does not approve KYC or enable money transfers.</p></div>
      <p className="auth-legal-line">Keep your sign-in details private and secure.</p>
    </div>
  </section>;
}
