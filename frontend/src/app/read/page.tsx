"use client";

import { PassagePicker } from "@/components/PassagePicker";
import { RequireAuth } from "@/components/RequireAuth";

export default function ReadPage() {
  return <RequireAuth skeleton="list">{({ settings }) => <PassagePicker settings={settings} />}</RequireAuth>;
}
