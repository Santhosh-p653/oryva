import { LibraryBig, LogIn, Newspaper, ShieldCheck } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { Logo } from "./Logo";

/** Header and footer for the public pages and the sign-in pages. Server component. */
export function PublicShell({ children, current }: { children: ReactNode; current?: "/" | "/library" | "/news" | "/privacy" }) {
  const here = (path: string) => (current === path ? ("page" as const) : undefined);
  return (
    <div className="frame">
      <header className="site-header">
        <div className="site-header-inner">
          <Logo href="/" />
          <nav aria-label="Main" className="main-nav">
            <ul>
              <li>
                <Link href="/library" className="nav-link" aria-current={here("/library")}>
                  <LibraryBig size={20} strokeWidth={1.75} aria-hidden="true" />
                  <span>Library</span>
                </Link>
              </li>
              <li>
                <Link href="/news" className="nav-link" aria-current={here("/news")}>
                  <Newspaper size={20} strokeWidth={1.75} aria-hidden="true" />
                  <span>News</span>
                </Link>
              </li>
              <li>
                <Link href="/privacy" className="nav-link" aria-current={here("/privacy")}>
                  <ShieldCheck size={20} strokeWidth={1.75} aria-hidden="true" />
                  <span>Privacy</span>
                </Link>
              </li>
              <li>
                <Link href="/login" className="nav-link">
                  <LogIn size={20} strokeWidth={1.75} aria-hidden="true" />
                  <span>Log in</span>
                </Link>
              </li>
            </ul>
          </nav>
          <Link href="/register" className="btn primary header-cta">
            Get started
          </Link>
        </div>
      </header>
      <div id="content" className="frame-content" tabIndex={-1}>
        {children}
      </div>
      <footer className="site-footer">
        <div className="site-footer-inner">
          <p className="muted">
            ORYVA · reading practice with comprehension checks. Passages are public-domain texts from Internet Archive,
            credited on each page.
          </p>
          <nav aria-label="Footer">
            <ul>
              <li>
                <Link href="/">Home</Link>
              </li>
              <li>
                <Link href="/library">Passage library</Link>
              </li>
              <li>
                <Link href="/news">Daily newspaper</Link>
              </li>
              <li>
                <Link href="/privacy">Privacy</Link>
              </li>
              <li>
                <Link href="/register">Create an account</Link>
              </li>
            </ul>
          </nav>
        </div>
      </footer>
    </div>
  );
}
