"use client";

import dynamic from "next/dynamic";
import { useParams } from "next/navigation";
import { RequireAuth } from "@/components/RequireAuth";
import { SectionSkeleton } from "@/components/Skeleton";

// The activity hub carries VoiceInput (recording) and EvaluationView (with ListenControl). Load them on this page only.
const ActivityHub = dynamic(() => import("@/components/ActivityHub").then((m) => m.ActivityHub), {
  loading: () => <SectionSkeleton label="Loading activities" lines={4} />,
});

export default function ActivitiesPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  return (
    <RequireAuth>
      {() => (
        <main className="card wide">
          <ActivityHub sessionId={decodeURIComponent(sessionId)} />
        </main>
      )}
    </RequireAuth>
  );
}
