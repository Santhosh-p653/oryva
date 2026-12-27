import Link from "next/link";

/** Wordmark with a small mark. The text is the accessible name; the mark is decorative. */
export function Logo({ href }: { href: string }) {
  return (
    <Link href={href} className="logo">
      <svg className="logo-mark" width="28" height="28" viewBox="0 0 32 32" aria-hidden="true" focusable="false">
        <rect width="32" height="32" rx="8" fill="currentColor" />
        <circle cx="16" cy="16" r="7.5" fill="none" stroke="var(--on-primary)" strokeWidth="3" />
        <circle cx="16" cy="16" r="2.2" fill="var(--on-primary)" />
      </svg>
      <span className="logo-text">ORYVA</span>
    </Link>
  );
}
