import { expect, test } from "@playwright/test";

// Deterministic ~80-second 1080p release walkthrough covering every major Oryva module.
// Fake demo account only; zero secrets, zero live Sarvam calls.
test("Oryva release walkthrough", async ({ page }) => {
  // 1. Public home landing page (~8s)
  await page.goto("/");
  await expect(page.locator("h1")).toBeVisible();
  await page.waitForTimeout(3000);
  await page.evaluate(() => window.scrollBy({ top: 520, behavior: "smooth" }));
  await page.waitForTimeout(3000);
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" }));
  await page.waitForTimeout(1500);

  // 2. Auth: login page preview, then register deterministic demo user (~8s)
  await page.goto("/login");
  await expect(page.getByLabel("Email address")).toBeVisible();
  await page.waitForTimeout(2500);

  const suffix = process.env.GITHUB_RUN_ID || String(Date.now());
  await page.goto("/register");
  await page.getByLabel("Email address").fill(`demo-${suffix}@oryva.example`);
  await page.getByLabel("Password").fill("demo-password-not-real-123");
  await page.waitForTimeout(2000);
  await page.getByRole("button", { name: "Create account" }).click();

  // 3. Onboarding: Tamil-first reading comfort & live preview (~10s)
  await expect(page.getByRole("heading", { name: "Language and goal" })).toBeVisible();
  await page.getByLabel("I want to read in").selectOption("ta");
  await page.waitForTimeout(3000);
  await page.getByRole("button", { name: "Next" }).click();

  await expect(page.getByRole("heading", { name: "Reading comfort" })).toBeVisible();
  await page.getByLabel("Font").selectOption("serif");
  await page.getByLabel(/^Text size/).fill("26");
  await page.waitForTimeout(4500);
  await page.getByRole("button", { name: "Next" }).click();
  await page.waitForTimeout(1500);
  await page.getByRole("button", { name: "Finish setup" }).click();

  // 4. Dashboard: personal baseline progress (~8s)
  await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();
  await expect(page.getByRole("heading", { name: /Set your Tamil baseline/i })).toBeVisible();
  await page.waitForTimeout(7000);

  // 5. Language switching & passage picker across Hindi, English, Tamil (~10s)
  await page.getByRole("link", { name: "Choose your first passage" }).click();
  await expect(page.getByRole("heading", { name: "Choose a passage" })).toBeVisible();
  for (const code of ["hi", "en", "ta"]) {
    await page.getByLabel("Language").selectOption(code);
    await expect(page.locator(`a.passage-card[lang="${code}"]`).first()).toBeVisible();
    await page.waitForTimeout(3000);
  }

  // 6. Tamil paragraph reading mode (~10s)
  await page.locator('a.passage-card[lang="ta"]').first().click();
  await page.getByRole("button", { name: "Start" }).click();
  await expect(page.getByTestId("passage-text")).toHaveAttribute("lang", "ta");
  await page.waitForTimeout(9000);

  // 7. Settings: reading comfort & support language (~7s)
  await page.goto("/settings");
  await expect(page.locator("h1")).toBeVisible();
  await page.waitForTimeout(3500);
  await page.evaluate(() => window.scrollBy({ top: 450, behavior: "smooth" }));
  await page.waitForTimeout(3000);

  // 8. Sarvam AI tools hub (/tools/scan): Document AI, Transliterate, Samvaad Voice Agent, Content Studio (~14s)
  await page.goto("/tools/scan");
  await expect(page.getByRole("heading", { name: "Scan and transliterate" })).toBeVisible();
  await expect(page.getByRole("heading", { name: /Voice assistant/i })).toBeVisible();
  await page.waitForTimeout(4000);
  await page.evaluate(() => window.scrollBy({ top: 650, behavior: "smooth" }));
  await page.waitForTimeout(4500);
  await page.evaluate(() => window.scrollBy({ top: 750, behavior: "smooth" }));
  await page.waitForTimeout(4500);

  // 9. Public passage library closing frame (~6s)
  await page.goto("/library");
  await expect(page.locator("h1")).toBeVisible();
  await page.waitForTimeout(5500);
});
