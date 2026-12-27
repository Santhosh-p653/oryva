"use client";

import { RequireAuth } from "@/components/RequireAuth";
import { ScanTransliterateTool } from "@/components/ScanTransliterateTool";

export default function ScanPage() {
  return <RequireAuth>{({ settings }) => <ScanTransliterateTool settings={settings} />}</RequireAuth>;
}
