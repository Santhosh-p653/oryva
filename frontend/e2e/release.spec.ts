import { expect, test } from "@playwright/test";

// Deterministic 1080p release walkthrough. Fake demo account only; zero secrets, zero live Sarvam calls.
test("Oryva release walkthrough", async ({ page }) => {
  // 1. Public home page
  await page.goto("/");
  await expect(page.locator("h1")).toBeVisible();
  await page.waitForTimeout(2500);

  // 2. Register deterministic demo user (unique per run via run id)
  const suffix = process.env.GITHUB_RUN_ID || String(Date.now());
  await page.goto("/register");
  await page.getByLabel("Email address").fill(`demo-${suffix}@oryva.example`);
  await page.getByLabel("Password").fill("demo-password-not-real-123");
  await page.getByRole("button", { name: "Create account" }).click();

  // 3. Onboarding: Tamil-first, serif font, comfortable text size
  await expect(page.getByRole("heading", { name: "Language and goal" })).toBeVisible();
  await page.getByLabel("I want to read in").selectOption("ta");
  await page.waitForTimeout(1000);
  await page.getByRole("button", { name: "Next" }).click();

  await expect(page.getByRole("heading", { name: "Reading comfort" })).toBeVisible();
  await page.getByLabel("Font").selectOption("serif");
  await page.getByLabel(/^Text size/).fill("26");
  await page.waitForTimeout(1800);
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByRole("button", { name: "Finish setup" }).click();

  // 4. Dashboard
  await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();
  await expect(page.getByRole("heading", { name: /Set your Tamil baseline/i })).toBeVisible();
  await page.waitForTimeout(2000);

  // 5. Passage picker across Hindi, English, and Tamil
  await page.getByRole("link", { name: "Choose your first passage" }).click();
  await expect(page.getByRole("heading", { name: "Choose a passage" })).toBeVisible();
  for (const code of ["hi", "en", "ta"]) {
    await page.getByLabel("Language").selectOption(code);
    await expect(page.locator(`a.passage-card[lang="${code}"]`).first()).toBeVisible();
    await page.waitForTimeout(1200);
  }

  // 6. Tamil paragraph reading mode
  await page.locator('a.passage-card[lang="ta"]').first().click();
  await page.getByRole("button", { name: "Start" }).click();
  await expect(page.getByTestId("passage-text")).toHaveAttribute("lang", "ta");
  await page.waitForTimeout(3500);

  // 7. Scan, Transliterate, and Sarvam Voice Agent screen (/tools/scan)
  await page.goto("/tools/scan");
  await expect(page.getByRole("heading", { name: "Scan and transliterate" })).toBeVisible();
  await expect(page.getByRole("heading", { name: /Voice assistant/i })).toBeVisible();
  await page.waitForTimeout(3000);

  // 8. Public passage library closing frame
  await page.goto("/library");
  await expect(page.locator("h1")).toBeVisible();
  await page.waitForTimeout(2000);
});
