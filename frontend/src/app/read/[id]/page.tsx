"use client";

import dynamic from "next/dynamic";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { ReadingSession } from "@/components/ReadingSession";
import { RequireAuth } from "@/components/RequireAuth";
import { PageSkeleton } from "@/components/Skeleton";
import type { Purpose } from "@/lib/api";
import type { Mode } from "@/lib/settings";

// Recording and upload code loads only when the reader chooses oral reading.
const OralReading = dynamic(() => import("@/components/OralReading").then((m) => m.OralReading), {
  loading: () => <PageSkeleton label="Loading oral reading" variant="reading" />,
});

function ReadPassage() {
  const { id } = useParams<{ id: string }>();
  const query = useSearchParams();
  const requested = query.get("mode");
  const purpose: Purpose = query.get("purpose") === "calibration" ? "calibration" : "practice";

  return (
    <RequireAuth skeleton="reading">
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
    <Suspense fallback={<PageSkeleton variant="reading" />}>
      <ReadPassage />
    </Suspense>
  );
}
