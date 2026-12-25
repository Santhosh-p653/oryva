"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { CalibrationStart } from "@/components/CalibrationStart";
import { RequireAuth } from "@/components/RequireAuth";
import type { Language } from "@/lib/settings";

function Calibrate() {
  const requested = useSearchParams().get("language");
  return (
    <RequireAuth>
      {({ settings }) => {
        const language: Language =
          requested === "en" || requested === "ta" ? requested : settings.language_preference;
        return <CalibrationStart language={language} />;
      }}
    </RequireAuth>
  );
}

export default function CalibratePage() {
  return (
    <Suspense fallback={<p role="status">Loading</p>}>
      <Calibrate />
    </Suspense>
  );
}
