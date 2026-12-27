"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { api, type User } from "@/lib/api";
import type { Settings } from "@/lib/settings";
import { AppShell } from "./AppShell";
import { PageSkeleton } from "./Skeleton";

type State = { phase: "loading" } | { phase: "ready"; user: User; settings: Settings };

/**
 * Client-side guard. The server is the real gate: every API call checks the session cookie.
 * Sends signed-out visitors to /login and applies the saved theme. Renders the app frame (AppShell)
 * with a skeleton while loading, so the screen is never blank. middleware.ts redirects earlier when there is
 * no session cookie at all.
 */
export function RequireAuth({
  children,
  skeleton = "page",
}: {
  children: (ctx: { user: User; settings: Settings }) => ReactNode;
  /** Shape of the placeholder shown while the session and settings load. */
  skeleton?: "page" | "list" | "reading";
}) {
  const router = useRouter();
  const [state, setState] = useState<State>({ phase: "loading" });

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [user, settings] = await Promise.all([api.me(), api.getSettings()]);
        if (cancelled) return;
        document.documentElement.dataset.theme = settings.theme;
        setState({ phase: "ready", user, settings });
      } catch {
        if (!cancelled) router.replace("/login");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [router]);

  if (state.phase === "loading") {
    return (
      <AppShell>
        <PageSkeleton variant={skeleton} />
      </AppShell>
    );
  }
  return <AppShell user={state.user}>{children({ user: state.user, settings: state.settings })}</AppShell>;
}
