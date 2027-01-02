"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Activity, ArrowLeftRight, Blocks, Globe2, Home, LockKeyhole, LogOut, Send, Settings, ShieldCheck, Wallet } from "lucide-react";

const navigation = [
  { heading: "YOUR MONEY" },
  { href: "/", label: "Overview", icon: Home },
  { href: "/wallet", label: "Global wallet", icon: Wallet },
  { href: "/send", label: "International transfer", icon: Send },
  { href: "/wallet-transfer", label: "Remit Instant", icon: ArrowLeftRight },
  { href: "/transactions", label: "Activity", icon: Activity },
  { heading: "EXPLORE REMIT" },
  { href: "/products", label: "All Remit products", icon: Blocks },
  { href: "/rates", label: "Exchange rates", icon: Globe2 },
  { href: "/settings", label: "Preferences & security", icon: Settings },
  { href: "/admin", label: "Operations centre", icon: ShieldCheck },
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
    fetch("/api/session/me", { method: "GET", credentials: "same-origin", cache: "no-store" })
      .then((response) => { if (active) setSignedIn(response.ok); })
      .catch(() => { if (active) setSignedIn(false); });
    return () => { active = false; };
  }, [pathname]);

  async function signOut() {
    try {
      await fetch("/api/session/logout", { method: "POST", credentials: "same-origin", cache: "no-store" });
    } catch {
      // Clear local session presentation even if the endpoint is temporarily unavailable.
    } finally {
      setSignedIn(false);
      router.replace("/login");
      router.refresh();
    }
  }

  return (
    <div className="dashboard">
      <aside className="sidebar">
        <Link className="logo" href="/" aria-label="REMIT home">REMIT<span>.</span></Link>
        <nav aria-label="Main navigation">
          {navigation.map((item) => {
            if ("heading" in item) return <p className="nav-label" key={item.heading}>{item.heading}</p>;
            const isActive = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href + "/"));
            return <Link className={`nav-item${isActive ? " active" : ""}`} href={item.href} key={item.href} aria-current={isActive ? "page" : undefined}>
              <item.icon size={17} strokeWidth={1.9} />{item.label}
            </Link>;
          })}
        </nav>
        <div className="sidebar-bottom">
          <ShieldCheck size={20} />
          <p>Built around trust.</p>
          <p>Secure account access and controlled financial operations.</p>
        </div>
      </aside>
      <main className="main">
        <header className="topbar">
          <div className="welcome"><h1>REMIT GLOBAL</h1><p>Your money, connected worldwide.</p></div>
          <div className="profile">
            {signedIn
              ? <><span className="session-indicator"><LockKeyhole size={14} /> Secure session</span><button className="text-button" type="button" onClick={signOut}><LogOut size={14} /> Sign out</button></>
              : <><Link href="/login">Sign in</Link><Link className="btn btn-primary" href="/register">Open account</Link></>}
          </div>
        </header>
        {children}
        <footer className="page-footer">REMIT Global · Secure financial services, built to connect.</footer>
      </main>
    </div>
  );
}
