import { NextResponse, type NextRequest } from "next/server";
import { isPrivatePath, SESSION_COOKIE } from "@/lib/site";

/**
 * Usability redirect only. A visitor with no session cookie who opens a private route goes to
 * /login?next=<path>. The cookie is not validated here; the backend checks the session on every API call.
 */
export function middleware(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  if (!isPrivatePath(pathname) || request.cookies.has(SESSION_COOKIE)) return NextResponse.next();
  const url = request.nextUrl.clone();
  url.pathname = "/login";
  url.search = `?next=${encodeURIComponent(pathname + search)}`;
  return NextResponse.redirect(url);
}

// Must match PRIVATE_PATHS in lib/site.ts. Next.js needs literal values here.
export const config = {
  matcher: [
    "/dashboard/:path*",
    "/read/:path*",
    "/calibrate/:path*",
    "/activities/:path*",
    "/tools/:path*",
    "/settings/:path*",
    "/onboarding/:path*",
  ],
};
