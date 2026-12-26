import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "Oryva: Read Faster. Understand Deeper. Remember Longer.",
  description: "Oryva helps you read faster without losing understanding, in English and 10 Indian languages.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a className="skip-link" href="#main">
          Skip to main content
        </a>
        <div id="main">{children}</div>
      </body>
    </html>
  );
}
