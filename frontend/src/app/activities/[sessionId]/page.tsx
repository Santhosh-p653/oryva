"use client";

import { useParams } from "next/navigation";
import { ActivityHub } from "@/components/ActivityHub";
import { RequireAuth } from "@/components/RequireAuth";

export default function ActivitiesPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  return (
    <RequireAuth>
      {() => (
        <main className="card">
          <ActivityHub sessionId={decodeURIComponent(sessionId)} />
        </main>
      )}
    </RequireAuth>
  );
}
