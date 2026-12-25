"use client";

import { PassagePicker } from "@/components/PassagePicker";
import { RequireAuth } from "@/components/RequireAuth";

export default function ReadPage() {
  return <RequireAuth>{({ settings }) => <PassagePicker settings={settings} />}</RequireAuth>;
}
