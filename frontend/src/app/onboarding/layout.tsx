import type { Metadata } from "next";
import type { ReactNode } from "react";
import { privatePageMetadata } from "@/lib/seo";

export const metadata: Metadata = privatePageMetadata("Set up");

export default function Layout({ children }: { children: ReactNode }) {
  return children;
}
