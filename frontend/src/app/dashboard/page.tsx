"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { RequireAuth } from "@/components/RequireAuth";
import { api } from "@/lib/api";

export default function DashboardPage() {
  const router = useRouter();
  return (
    <RequireAuth>
      {({ user, settings }) => (
        <main className="card">
          <h1>Hello, Reader</h1>
          <p className="muted">Signed in as {user.email}.</p>
          <p>
            Language: {settings.language_preference === "ta" ? "Tamil" : "English"}. Target speed: {settings.target_wpm} WPM.
          </p>
          <p className="muted">Reading practice arrives in the next phase.</p>
          <div className="actions">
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
