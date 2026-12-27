import { defineConfig } from "@playwright/test";

// Demo recording only (docs/demo/context.md). Uses the installed Microsoft Edge, so no browser download.
// Start the backend (scripts/demo_server.py) and `npm run dev` before running `npx playwright test`.
export default defineConfig({
  testDir: "./e2e",
  outputDir: "../docs/demo/output",
  timeout: 300_000,
  expect: { timeout: 60_000 },
  globalSetup: "./e2e/warmup.ts",
  workers: 1,
  retries: 0,
  reporter: [["list"]],
  use: {
    channel: "msedge",
    baseURL: "http://localhost:3000",
    viewport: { width: 1280, height: 720 },
    video: { mode: "on", size: { width: 1280, height: 720 } },
    launchOptions: { slowMo: 400 },
    actionTimeout: 30_000,
    navigationTimeout: 60_000,
  },
});
