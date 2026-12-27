// @vitest-environment node
import { NextRequest } from "next/server";
import { describe, expect, it } from "vitest";
import { safeNextPath } from "@/lib/site";
import { config, middleware } from "./middleware";

function run(path: string, cookie?: string) {
  const req = new NextRequest(`http://localhost:3000${path}`, cookie ? { headers: { cookie } } : undefined);
  return middleware(req);
}

describe("middleware", () => {
  it.each(["/dashboard", "/read", "/read/en-aesop-lion-and-mouse", "/calibrate", "/activities/s1", "/tools/scan", "/settings", "/onboarding"])(
    "sends a visitor without a session cookie from %s to /login?next=",
    (path) => {
      const res = run(path);
      expect(res.status).toBe(307);
      const to = new URL(res.headers.get("location")!);
      expect(to.pathname).toBe("/login");
      expect(to.searchParams.get("next")).toBe(path);
    },
  );

  it("keeps the query string in next", () => {
    const to = new URL(run("/read/p1?mode=rsvp").headers.get("location")!);
    expect(to.searchParams.get("next")).toBe("/read/p1?mode=rsvp");
  });

  it("lets a visitor with a session cookie through", () => {
    const res = run("/dashboard", "oryva_session=abc");
    expect(res.headers.get("location")).toBeNull();
    expect(res.headers.get("x-middleware-next")).toBe("1");
  });

  it("does not touch public pages", () => {
    for (const path of ["/", "/library", "/privacy", "/login", "/reading-list"]) {
      expect(run(path).headers.get("location")).toBeNull();
    }
  });

  it("matches every private route", () => {
    expect(config.matcher).toEqual([
      "/dashboard/:path*",
      "/read/:path*",
      "/calibrate/:path*",
      "/activities/:path*",
      "/tools/:path*",
      "/settings/:path*",
      "/onboarding/:path*",
    ]);
  });
});

describe("safeNextPath", () => {
  it("accepts same-site paths only", () => {
    expect(safeNextPath("/read/p1?mode=rsvp")).toBe("/read/p1?mode=rsvp");
    for (const bad of ["//evil.example", "https://evil.example", "/\\evil.example", "dashboard", "", null, "/a\nb"]) {
      expect(safeNextPath(bad)).toBeNull();
    }
  });
});
