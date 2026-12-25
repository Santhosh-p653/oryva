"use client";

import Link from "next/link";
import { RequireAuth } from "@/components/RequireAuth";
import { SettingsForm } from "@/components/SettingsForm";

export default function SettingsPage() {
  return (
    <RequireAuth>
      {({ settings }) => (
        <>
          <SettingsForm initial={settings} onSaved={(s) => (document.documentElement.dataset.theme = s.theme)} />
          <p className="muted" style={{ textAlign: "center" }}>
            <Link href="/dashboard">Back to dashboard</Link>
          </p>
        </>
      )}
    </RequireAuth>
  );
}
