"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Eye, EyeOff, Globe2, ShieldCheck } from "lucide-react";
import { apiRequest } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await apiRequest<{ success: boolean }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email: email.trim(), password }),
      }, false);
      router.push("/");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to sign in. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return <section className="auth-layout">
    <div className="auth-story">
      <Link href="/" className="auth-brand" aria-label="REMIT home"><span>R</span> REMIT<span className="auth-brand-dot">.</span></Link>
      <div className="auth-story-copy">
        <span className="auth-eyebrow"><Globe2 size={14} /> FINANCIAL CONNECTIONS, WITHOUT BORDERS</span>
        <h2>Your financial world, <em>connected.</em></h2>
        <p>One place to access your Remit account and the services designed to connect money, people and businesses across borders.</p>
      </div>
      <div className="auth-story-foot"><ShieldCheck size={17} /><span>Security-first account access<br /><small>Your credentials are protected in transit.</small></span></div>
    </div>
    <div className="auth-panel">
      <div className="auth-panel-top"><span>WELCOME BACK</span><span>PERSONAL ACCOUNT</span></div>
      <div className="auth-heading"><h1>Sign in</h1><p>Enter your details to continue to Remit.</p></div>
      <form className="auth-form auth-form-modern" onSubmit={submit}>
        <div className="auth-field"><label htmlFor="login-email">Email address</label><input id="login-email" type="email" autoComplete="email" inputMode="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></div>
        <div className="auth-field"><label htmlFor="login-password">Password</label><div className="auth-password-wrap"><input id="login-password" type={showPassword ? "text" : "password"} autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Enter your password" /><button type="button" className="auth-password-toggle" onClick={() => setShowPassword((value) => !value)} aria-label={showPassword ? "Hide password" : "Show password"}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></div></div>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="auth-submit" disabled={busy}>{busy ? "Signing in…" : <>Continue securely <ArrowRight size={17} /></>}</button>
      </form>
      <p className="auth-switch">New to Remit? <Link href="/register">Create your account <ArrowRight size={14} /></Link></p>
      <div className="auth-security-note"><ShieldCheck size={16} /><p>Your session is stored in a Secure, HttpOnly cookie and is not accessible to browser JavaScript.</p></div>
      <p className="auth-legal-line">By continuing, you are accessing your Remit account.</p>
    </div>
  </section>;
}
