"use client";

import { useParams, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { OralReading } from "@/components/OralReading";
import { ReadingSession } from "@/components/ReadingSession";
import { RequireAuth } from "@/components/RequireAuth";
import type { Purpose } from "@/lib/api";
import type { Mode } from "@/lib/settings";

function ReadPassage() {
  const { id } = useParams<{ id: string }>();
  const query = useSearchParams();
  const requested = query.get("mode");
  const purpose: Purpose = query.get("purpose") === "calibration" ? "calibration" : "practice";

  return (
    <RequireAuth>
      {({ settings }) => {
        if (requested === "oral" && purpose === "practice") {
          return <OralReading passageId={decodeURIComponent(id)} settings={settings} />;
        }
        // Calibration always uses paragraph mode (ADR-005).
        const mode: Mode =
          purpose === "calibration"
            ? "paragraph"
            : requested === "rsvp" || requested === "paragraph"
              ? requested
              : settings.default_mode;
        return (
          <ReadingSession passageId={decodeURIComponent(id)} mode={mode} settings={settings} purpose={purpose} />
        );
      }}
    </RequireAuth>
  );
}

export default function ReadPassagePage() {
  // useSearchParams needs a Suspense boundary in the App Router.
  return (
    <Suspense fallback={<p role="status">Loading</p>}>
      <ReadPassage />
    </Suspense>
  );
}
