import type { Metadata } from "next";
import { AuthForm } from "@/components/AuthForm";
import { PublicShell } from "@/components/PublicShell";
import { privatePageMetadata } from "@/lib/seo";
import { safeNextPath } from "@/lib/site";

export const metadata: Metadata = privatePageMetadata("Log in");

export default async function LoginPage({ searchParams }: { searchParams: Promise<{ next?: string | string[] }> }) {
  const { next } = await searchParams;
  return (
    <PublicShell>
      <AuthForm mode="login" nextPath={safeNextPath(Array.isArray(next) ? next[0] : next) ?? undefined} />
    </PublicShell>
  );
}
