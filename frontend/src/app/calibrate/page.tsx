"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { CalibrationStart } from "@/components/CalibrationStart";
import { RequireAuth } from "@/components/RequireAuth";
import { PageSkeleton } from "@/components/Skeleton";
import { isLanguage, type Language } from "@/lib/settings";

function Calibrate() {
  const requested = useSearchParams().get("language");
  return (
    <RequireAuth>
      {({ settings }) => {
        const language: Language =
          isLanguage(requested) ? requested : settings.language_preference;
        return <CalibrationStart language={language} />;
      }}
    </RequireAuth>
  );
}

export default function CalibratePage() {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <Calibrate />
    </Suspense>
  );
}
