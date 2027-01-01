"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ArrowLeftRight,
  Bell,
  Globe,
  Home,
  Send,
  Settings,
  ShieldCheck,
  Wallet,
} from "lucide-react";

const navigation = [
  { href: "/", label: "Dashboard", icon: Home },
  { href: "/send", label: "Send Money", icon: Send },
  { href: "/wallet-transfer", label: "Remit-to-Remit", icon: ArrowLeftRight },
  { href: "/transactions", label: "Transactions", icon: ArrowLeftRight },
  { href: "/wallet", label: "Wallet", icon: Wallet },
  { href: "/rates", label: "Exchange Rates", icon: Globe },
  { href: "/settings", label: "Settings", icon: Settings },
  { href: "/admin", label: "Admin Portal", icon: ShieldCheck },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [signedIn, setSignedIn] = useState(false);

  useEffect(() => {
    let active = true;
    if (pathname === "/login" || pathname === "/register") {
      setSignedIn(false);
      return () => { active = false; };
    }

    fetch("/api/session/me", {
      method: "GET",
      credentials: "same-origin",
      cache: "no-store",
    })
      .then((response) => {
        if (active) setSignedIn(response.ok);
      })
      .catch(() => {
        if (active) setSignedIn(false);
      });

    return () => { active = false; };
  }, [pathname]);

  async function signOut() {
    try {
      await fetch("/api/session/logout", {
        method: "POST",
        credentials: "same-origin",
        cache: "no-store",
      });
    } catch {
      // Clear the local UI state even if the API is temporarily unreachable.
    } finally {
      setSignedIn(false);
      router.replace("/login");
      router.refresh();
    }
  }

  return (
    <div className="dashboard">
      <aside className="sidebar">
        <Link className="logo" href="/">REMIT<span>.</span></Link>
        <p className="nav-label">MENU</p>
        <nav aria-label="Main navigation">
          {navigation.map(({ href, label, icon: Icon }) => {
            const active = pathname === href;
            return (
              <Link
                className={`nav-item${active ? " active" : ""}`}
                href={href}
                key={href}
                aria-current={active ? "page" : undefined}
              >
                <Icon size={17} /> {label}
              </Link>
            );
          })}
        </nav>
        <div className="sidebar-bottom">
          <ShieldCheck size={20} />
          <p>Secure international payments.</p>
          <p>REMIT Financial Platform</p>
        </div>
      </aside>
      <main className="main">
        <header className="topbar">
          <div className="welcome">
            <h1>REMIT</h1>
            <p>Manage your money across borders.</p>
          </div>
          <div className="profile">
            <Bell size={21} />
            {signedIn ? <><span>Signed in</span><button className="text-button" type="button" onClick={signOut}>Sign out</button></> : <><Link href="/login">Sign in</Link><Link href="/register">Register</Link></>}
          </div>
        </header>
        {children}
        <footer className="page-footer">© 2026 REMIT. All rights reserved.</footer>
      </main>
    </div>
  );
}
