"use client";

import { RequireAuth } from "@/components/RequireAuth";
import { SettingsForm } from "@/components/SettingsForm";

export default function SettingsPage() {
  return (
    <RequireAuth>
      {({ settings }) => (
        <SettingsForm initial={settings} onSaved={(s) => (document.documentElement.dataset.theme = s.theme)} />
      )}
    </RequireAuth>
  );
}
