import { defineConfig } from "@playwright/test";

// Captures one clean desktop screenshot per module into docs/screenshots/.
const channel = process.env.PLAYWRIGHT_CHANNEL || (process.env.CI ? undefined : "msedge");

export default defineConfig({
  testDir: "./e2e",
  testMatch: "screenshots.spec.ts",
  outputDir: "../docs/screenshots/.tmp",
  timeout: 180_000,
  expect: { timeout: 30_000 },
  globalSetup: "./e2e/warmup.ts",
  workers: 1,
  retries: 0,
  reporter: [["list"]],
  use: {
    ...(channel ? { channel } : {}),
    baseURL: process.env.ORYVA_FRONTEND_URL || "http://127.0.0.1:3000",
    viewport: { width: 1440, height: 900 },
    actionTimeout: 30_000,
    navigationTimeout: 60_000,
  },
});
