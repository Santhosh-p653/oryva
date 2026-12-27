import { expect, test } from "@playwright/test";

// Short demo clip (about 20 s): register, onboarding, switch languages, read a Tamil passage.
// Fake user only. No AI calls.
test.use({ launchOptions: { slowMo: 150 } });

test("Oryva short demo", async ({ page }) => {
  await page.goto("/register");
  await page.getByLabel("Email address").fill(`demo+${Date.now()}@example.com`);
  await page.getByLabel("Password").fill("demo-password-123");
  await page.getByRole("button", { name: "Create account" }).click();

  await expect(page.getByRole("heading", { name: "Language and goal" })).toBeVisible();
  await page.getByLabel("I want to read in").selectOption("ta");
  await page.getByRole("button", { name: "Next" }).click();
  await expect(page.getByRole("heading", { name: "Reading comfort" })).toBeVisible();
  await page.getByLabel("Font").selectOption("serif");
  await page.getByLabel(/^Text size/).fill("26");
  await page.waitForTimeout(1200);
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByRole("button", { name: "Finish setup" }).click();

  await expect(page.getByRole("heading", { name: "Hello, Reader" })).toBeVisible();
  await page.getByRole("link", { name: "Start reading" }).click();
  await expect(page.getByRole("heading", { name: "Choose a passage" })).toBeVisible();
  for (const code of ["hi", "en", "ta"]) {
    await page.getByLabel("Language").selectOption(code);
    await expect(page.locator(`a.passage-link[lang="${code}"]`).first()).toBeVisible();
    await page.waitForTimeout(1000);
  }
  await page.locator('a.passage-link[lang="ta"]').first().click();
  await page.getByRole("button", { name: "Start" }).click();
  await expect(page.getByTestId("passage-text")).toHaveAttribute("lang", "ta");
  await page.waitForTimeout(3500);
});
