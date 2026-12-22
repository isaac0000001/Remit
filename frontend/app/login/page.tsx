"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { apiRequest, saveToken } from "@/lib/api";

type LoginResult = { access_token: string; token_type: string; expires_in: number };

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const result = await apiRequest<LoginResult>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      }, false);
      saveToken(result.access_token);
      router.push("/");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to sign in.");
    } finally {
      setBusy(false);
    }
  }

  return <section className="card content-card auth-card">
    <h2>Sign in to REMIT</h2>
    <p className="muted">Access your customer account.</p>
    <form className="auth-form" onSubmit={submit}>
      <label htmlFor="login-email">Email address</label>
      <input id="login-email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      <label htmlFor="login-password">Password</label>
      <input id="login-password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="send-button" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
    </form>
    <p className="muted">New to REMIT? <Link href="/register">Create an account</Link></p>
    <p className="demo-notice">Your access token is kept in this browser tab only. A secure HttpOnly-cookie session should replace this temporary integration before production.</p>
  </section>;
}
