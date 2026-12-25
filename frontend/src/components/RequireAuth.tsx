"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { api, type User } from "@/lib/api";
import type { Settings } from "@/lib/settings";

type State = { phase: "loading" } | { phase: "ready"; user: User; settings: Settings };

/**
 * Client-side guard. The server is the real gate: every API call checks the session cookie.
 * Sends signed-out visitors to /login and applies the saved theme.
 */
export function RequireAuth({ children }: { children: (ctx: { user: User; settings: Settings }) => ReactNode }) {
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
      <main className="card narrow" aria-busy="true">
        <p role="status">Loading</p>
      </main>
    );
  }
  return <>{children({ user: state.user, settings: state.settings })}</>;
}
