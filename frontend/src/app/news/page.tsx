import type { Metadata } from "next";
import { DailyNewsReader } from "@/components/DailyNewsReader";
import { PublicShell } from "@/components/PublicShell";
import { publicPageMetadata } from "@/lib/seo";

export const metadata: Metadata = publicPageMetadata("news");

export default function NewsPage() {
  return (
    <PublicShell current="/news">
      <DailyNewsReader />
    </PublicShell>
  );
}
