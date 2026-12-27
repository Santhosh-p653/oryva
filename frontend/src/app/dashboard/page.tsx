"use client";

import { DashboardHome } from "@/components/DashboardHome";
import { RequireAuth } from "@/components/RequireAuth";

export default function DashboardPage() {
  return <RequireAuth>{({ user, settings }) => <DashboardHome user={user} settings={settings} />}</RequireAuth>;
}
