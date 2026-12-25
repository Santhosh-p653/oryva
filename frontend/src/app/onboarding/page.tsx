"use client";

import { OnboardingWizard } from "@/components/OnboardingWizard";
import { RequireAuth } from "@/components/RequireAuth";

export default function OnboardingPage() {
  return <RequireAuth>{({ settings }) => <OnboardingWizard initial={settings} />}</RequireAuth>;
}
