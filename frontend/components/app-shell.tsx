"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { clearToken, getToken } from "@/lib/api";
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
  { href: "/transactions", label: "Transactions", icon: ArrowLeftRight },
  { href: "/wallet", label: "Wallet", icon: Wallet },
  { href: "/rates", label: "Exchange Rates", icon: Globe },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [signedIn, setSignedIn] = useState(false);

  useEffect(() => { setSignedIn(Boolean(getToken())); }, [pathname]);

  function signOut() {
    clearToken();
    setSignedIn(false);
    router.push("/login");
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
