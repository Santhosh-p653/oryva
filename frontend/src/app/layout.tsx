import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import type { ReactNode } from "react";
import { rootMetadata } from "@/lib/seo";
import "./globals.css";

// Self-hosted at build time. adjustFontFallback sizes a local fallback to Inter's metrics, so text does not
// shift when the font arrives. Latin only: Indic scripts use the system fonts in --font-ui.
const inter = Inter({ subsets: ["latin"], display: "swap", variable: "--font-inter", adjustFontFallback: true });

export const metadata: Metadata = rootMetadata();

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#faf9f7" },
    { media: "(prefers-color-scheme: dark)", color: "#0c0a09" },
  ],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <body>
        <a className="skip-link" href="#content">
          Skip to main content
        </a>
        {children}
      </body>
    </html>
  );
}
