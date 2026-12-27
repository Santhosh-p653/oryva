import { defineConfig } from "@playwright/test";

// Release-video recording at 1080p (docs/release-video.md).
// Uses Chromium in CI and installed Microsoft Edge locally when PLAYWRIGHT_CHANNEL=msedge.
const channel = process.env.PLAYWRIGHT_CHANNEL || (process.env.CI ? undefined : "msedge");

export default defineConfig({
  testDir: "./e2e",
  testMatch: "release.spec.ts",
  outputDir: "../videos/output/raw",
  timeout: 300_000,
  expect: { timeout: 60_000 },
  globalSetup: "./e2e/warmup.ts",
  workers: 1,
  retries: 0,
  reporter: [["list"]],
  use: {
    ...(channel ? { channel } : {}),
    baseURL: process.env.ORYVA_FRONTEND_URL || "http://localhost:3000",
    viewport: { width: 1920, height: 1080 },
    video: { mode: "on", size: { width: 1920, height: 1080 } },
    launchOptions: { slowMo: Number(process.env.ORYVA_DEMO_SLOWMO || 200) },
    actionTimeout: 30_000,
    navigationTimeout: 60_000,
  },
});
