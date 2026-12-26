"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { BaselineSummary } from "@/components/BaselineSummary";
import { RequireAuth } from "@/components/RequireAuth";
import { api } from "@/lib/api";
import { LANGUAGE_NAMES } from "@/lib/settings";

export default function DashboardPage() {
  const router = useRouter();
  return (
    <RequireAuth>
      {({ user, settings }) => (
        <main className="card">
          <h1>Hello, Reader</h1>
          <p className="muted">Signed in as {user.email}.</p>
          <p>
            Language: {LANGUAGE_NAMES[settings.language_preference]}. Target speed: {settings.target_wpm} WPM.
          </p>
          <BaselineSummary />
          <div className="actions">
            <Link href="/read" className="btn primary">
              Start reading
            </Link>
            <Link href="/settings" className="btn">
              Settings
            </Link>
            <button
              type="button"
              className="btn"
              onClick={async () => {
                await api.logout();
                router.replace("/login");
              }}
            >
              Log out
            </button>
          </div>
        </main>
      )}
    </RequireAuth>
  );
}
