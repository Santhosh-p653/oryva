"use client";

import { BookOpen, ChartLine, LogOut, Newspaper, ScanText, Settings as SettingsIcon, Target, UserRound } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useRef, useState, type ReactNode } from "react";
import { api, type User } from "@/lib/api";
import { FocusModeContext } from "./FocusMode";
import { Logo } from "./Logo";

export const NAV_ITEMS = [
  { href: "/read", label: "Read", icon: BookOpen, match: ["/read"] },
  { href: "/news", label: "News", icon: Newspaper, match: ["/news"] },
  { href: "/calibrate", label: "Practice", icon: Target, match: ["/calibrate", "/activities"] },
  { href: "/tools/scan", label: "Scan", icon: ScanText, match: ["/tools"] },
  { href: "/dashboard", label: "Progress", icon: ChartLine, match: ["/dashboard"] },
  { href: "/settings", label: "Settings", icon: SettingsIcon, match: ["/settings"] },
] as const;

export function isCurrent(pathname: string, match: readonly string[]): boolean {
  return match.some((m) => pathname === m || pathname.startsWith(`${m}/`));
}

function AccountMenu({ user }: { user: User }) {
  const router = useRouter();
  const menu = useRef<HTMLDetailsElement>(null);
  const [busy, setBusy] = useState(false);
  return (
    <details
      ref={menu}
      className="account"
      onKeyDown={(e) => {
        if (e.key === "Escape" && menu.current?.open) {
          menu.current.open = false;
          menu.current.querySelector("summary")?.focus();
        }
      }}
    >
      <summary className="btn ghost">
        <UserRound size={20} strokeWidth={1.75} aria-hidden="true" />
        <span>Account</span>
      </summary>
      <div className="account-panel">
        <p className="muted account-email">
          Signed in as <span className="account-address">{user.email}</span>
        </p>
        <button
          type="button"
          className="btn"
          disabled={busy}
          onClick={async () => {
            setBusy(true);
            try {
              await api.logout();
            } finally {
              router.replace("/login");
            }
          }}
        >
          <LogOut size={20} strokeWidth={1.75} aria-hidden="true" />
          <span>Log out</span>
        </button>
      </div>
    </details>
  );
}

/**
 * Header, navigation and footer for the signed-in app. While a passage is being read, the frame is
 * hidden (focus mode) and only the reading screen remains.
 */
export function AppShell({ user, children }: { user?: User; children: ReactNode }) {
  const pathname = usePathname() ?? "";
  const [focus, setFocus] = useState(false);

  return (
    <FocusModeContext.Provider value={setFocus}>
      <div className={`frame${focus ? " focus-mode" : ""}`}>
        <header className="site-header" hidden={focus}>
          <div className="site-header-inner">
            <Logo href="/dashboard" />
            <nav aria-label="Main" className="main-nav">
              <ul>
                {NAV_ITEMS.map(({ href, label, icon: Icon, match }) => (
                  <li key={href}>
                    <Link
                      href={href}
                      className="nav-link"
                      aria-current={isCurrent(pathname, match) ? "page" : undefined}
                    >
                      <Icon size={20} strokeWidth={1.75} aria-hidden="true" />
                      <span>{label}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
            {user ? <AccountMenu user={user} /> : <span className="account-placeholder" aria-hidden="true" />}
          </div>
        </header>
        <div id="content" className="frame-content" tabIndex={-1}>
          {children}
        </div>
        <footer className="site-footer" hidden={focus}>
          <div className="site-footer-inner">
            <p className="muted">ORYVA · reading practice with comprehension checks</p>
            <nav aria-label="Footer">
              <ul>
                <li>
                  <Link href="/library">Passage library</Link>
                </li>
                <li>
                  <Link href="/privacy">Privacy</Link>
                </li>
              </ul>
            </nav>
          </div>
        </footer>
      </div>
    </FocusModeContext.Provider>
  );
}
