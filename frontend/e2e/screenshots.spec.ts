import fs from "node:fs";
import path from "node:path";
import { expect, test } from "@playwright/test";

// Deterministic per-module screenshot capture into docs/screenshots/.
// Fake demo account only; zero secrets, zero live Sarvam calls.
const OUT_DIR = path.resolve(__dirname, "../../docs/screenshots");

async function snap(page: import("@playwright/test").Page, filename: string, fullPage = false) {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  await page.screenshot({ path: path.join(OUT_DIR, filename), fullPage });
}

test("Capture one screenshot per Oryva module", async ({ page }) => {
  const suffix = process.env.GITHUB_RUN_ID || String(Date.now());
  const email = `shots-${suffix}@oryva.example`;

  // 1. Public home page
  await page.goto("/");
  await expect(page.locator("h1")).toBeVisible();
  await page.waitForTimeout(400);
  await snap(page, "01-home.png", true);

  // 2. Login page
  await page.goto("/login");
  await expect(page.getByLabel("Email address")).toBeVisible();
  await page.waitForTimeout(300);
  await snap(page, "02-login.png");

  // 3. Register page
  await page.goto("/register");
  await expect(page.getByLabel("Email address")).toBeVisible();
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password").fill("demo-password-not-real-123");
  await snap(page, "03-register.png");
  await page.getByRole("button", { name: "Create account" }).click();

  // 4. Onboarding (Tamil-first reading comfort)
  await expect(page.getByRole("heading", { name: "Language and goal" })).toBeVisible();
  await page.getByLabel("I want to read in").selectOption("ta");
  await page.getByRole("button", { name: "Next" }).click();
  await expect(page.getByRole("heading", { name: "Reading comfort" })).toBeVisible();
  await page.getByLabel("Font").selectOption("serif");
  await page.getByLabel(/^Text size/).fill("26");
  await page.waitForTimeout(400);
  await snap(page, "04-onboarding.png");
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByRole("button", { name: "Finish setup" }).click();

  // 5. Dashboard
  await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();
  await page.waitForTimeout(400);
  await snap(page, "05-dashboard.png");

  // 6. Language change / passage picker
  await page.getByRole("link", { name: "Choose your first passage" }).click();
  await expect(page.getByRole("heading", { name: "Choose a passage" })).toBeVisible();
  await page.getByLabel("Language").selectOption("hi");
  await expect(page.locator('a.passage-card[lang="hi"]').first()).toBeVisible();
  await page.waitForTimeout(400);
  await snap(page, "06-language-change.png");

  // Switch back to Tamil for reading screenshot
  await page.getByLabel("Language").selectOption("ta");
  await expect(page.locator('a.passage-card[lang="ta"]').first()).toBeVisible();
  await page.locator('a.passage-card[lang="ta"]').first().click();

  // 7. Reading page (Tamil paragraph mode)
  await page.getByRole("button", { name: "Start" }).click();
  await expect(page.getByTestId("passage-text")).toHaveAttribute("lang", "ta");
  await page.waitForTimeout(400);
  await snap(page, "07-reading-page.png");

  // 8. Settings page (support language & typography)
  await page.goto("/settings");
  await expect(page.locator("h1")).toBeVisible();
  await page.waitForTimeout(400);
  await snap(page, "08-settings.png", true);

  // 9. Scan, Transliterate, Samvaad Voice Agent & Content Studio Dubbing
  await page.goto("/tools/scan");
  await expect(page.getByRole("heading", { name: "Scan and transliterate" })).toBeVisible();
  await expect(page.getByRole("heading", { name: /Voice assistant/i })).toBeVisible();
  await page.waitForTimeout(400);
  await snap(page, "09-ai-tools-scan.png", true);

  // 10. Public library
  await page.goto("/library");
  await expect(page.locator("h1")).toBeVisible();
  await page.waitForTimeout(400);
  await snap(page, "10-library.png", true);
});
