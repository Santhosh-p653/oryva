import type { Metadata } from "next";
import { AuthForm } from "@/components/AuthForm";
import { PublicShell } from "@/components/PublicShell";
import { privatePageMetadata } from "@/lib/seo";

export const metadata: Metadata = privatePageMetadata("Create an account");

export default function RegisterPage() {
  return (
    <PublicShell>
      <AuthForm mode="register" />
    </PublicShell>
  );
}
