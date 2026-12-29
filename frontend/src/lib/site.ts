/** Site-wide constants for routing and SEO. No secrets. */

export const SITE_NAME = "ORYVA";
export const DEFAULT_SITE_URL = "http://localhost:3000";
export const GA_MEASUREMENT_ID = "G-6LYW7J7CSG";
export const GOOGLE_SITE_VERIFICATION = "GuKPTRsDJPRUIV2JJxyTN_t5JxAiPAlGEkN7QZNrlN4";

/** Base URL for canonical links, Open Graph and the sitemap. Set NEXT_PUBLIC_SITE_URL in production. */
export function siteUrl(raw: string | undefined = process.env.NEXT_PUBLIC_SITE_URL): URL {
  const value = raw?.trim();
  if (value) {
    try {
      const url = new URL(value);
      if (url.protocol === "http:" || url.protocol === "https:") return url;
    } catch {
      /* fall through to the default */
    }
  }
  return new URL(DEFAULT_SITE_URL);
}

/** Absolute URL for a path on this site. */
export function absoluteUrl(path: string, base: URL = siteUrl()): string {
  return new URL(path, base).toString();
}

/** The only indexable pages. */
export const PUBLIC_PATHS = ["/", "/library", "/news", "/privacy"] as const;

/** Signed-in app routes. Middleware sends visitors without a session cookie to /login. */
export const PRIVATE_PATHS = ["/dashboard", "/read", "/calibrate", "/activities", "/tools", "/settings", "/onboarding"] as const;

/** Mirrors COOKIE_NAME in backend/app/main.py. */
export const SESSION_COOKIE = "oryva_session";

export function isPrivatePath(pathname: string): boolean {
  return PRIVATE_PATHS.some((p) => pathname === p || pathname.startsWith(`${p}/`));
}

/**
 * Accepts only same-site paths for the post-login redirect, so ?next= cannot send a reader to another site.
 * Returns null for anything else.
 */
export function safeNextPath(value: string | null | undefined): string | null {
  if (!value || value.length > 512) return null;
  if (!value.startsWith("/") || value.startsWith("//") || value.startsWith("/\\")) return null;
  if (/[\u0000-\u001f]/.test(value)) return null;
  try {
    const parsed = new URL(value, "http://same.invalid");
    if (parsed.origin !== "http://same.invalid") return null;
    return parsed.pathname + parsed.search + parsed.hash;
  } catch {
    return null;
  }
}
