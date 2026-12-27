import { readFileSync } from "node:fs";
import path from "node:path";
import { expect, test, type Page } from "@playwright/test";

// One scripted walk through Oryva for the demo video (docs/demo/context.md).
// Fake user and fake data only. The AI step makes live Sarvam calls through our backend.

interface CuratedQuestion {
  passage_id: string;
  prompt: string;
  options: string[];
  answer_index: number;
}

const QUESTIONS: CuratedQuestion[] = JSON.parse(
  readFileSync(path.join(__dirname, "..", "..", "content", "curated", "questions.json"), "utf-8"),
).questions;

const pause = (page: Page, ms: number) => page.waitForTimeout(ms);

async function answerQuiz(page: Page, passageId: string) {
  const qs = QUESTIONS.filter((q) => q.passage_id === passageId);
  for (const [i, q] of qs.entries()) {
    await expect(page.getByText(q.prompt)).toBeVisible();
    // Answer the last question wrongly, so comprehension and Effective WPM visibly differ from WPM.
    const pick = i === qs.length - 1 ? (q.answer_index + 1) % q.options.length : q.answer_index;
    await page.getByRole("radio", { name: q.options[pick], exact: true }).check();
    await page.getByRole("button", { name: i === qs.length - 1 ? "See my score" : "Next question" }).click();
  }
}

test("Oryva demo", async ({ page }) => {
  const email = `demo+${Date.now()}@example.com`;

  // Register a fake user.
  await page.goto("/register");
  await expect(page.getByRole("heading", { name: "Create your account" })).toBeVisible();
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password").fill("demo-password-123");
  await page.getByRole("button", { name: "Create account" }).click();

  // Onboarding: language and goal, typography with live preview, pace.
  await expect(page.getByRole("heading", { name: "Language and goal" })).toBeVisible();
  await page.getByLabel("I want to read in").selectOption("en");
  await page.getByLabel("My main goal").selectOption("study");
  await page.getByRole("button", { name: "Next" }).click();

  await expect(page.getByRole("heading", { name: "Reading comfort" })).toBeVisible();
  await page.getByLabel("Font").selectOption("serif");
  await page.getByLabel(/^Text size/).fill("26");
  await page.getByLabel(/^Line spacing/).fill("2");
  await page.getByLabel(/^Letter spacing/).fill("0.03");
  await pause(page, 1500);
  await page.getByRole("button", { name: "Next" }).click();

  await expect(page.getByRole("heading", { name: "Pace" })).toBeVisible();
  await page.getByLabel("Reading mode").selectOption("paragraph");
  await page.getByLabel("Target speed (words per minute)").fill("300");
  await page.getByRole("button", { name: "Finish setup" }).click();

  // Dashboard, then read an English passage in paragraph mode.
  await expect(page.getByRole("heading", { name: "Hello, Reader" })).toBeVisible();
  await pause(page, 1500);
  await page.getByRole("link", { name: "Start reading" }).click();
  await expect(page.getByRole("heading", { name: "Choose a passage" })).toBeVisible();
  await page.getByLabel("Reading mode").selectOption("paragraph");
  await page.getByRole("link", { name: /The Lion and the Mouse/ }).click();

  await page.getByRole("button", { name: "Start" }).click();
  await expect(page.getByTestId("passage-text")).toContainText("A Lion lay asleep");
  await page.mouse.wheel(0, 300);
  await pause(page, 12_000);
  await page.mouse.wheel(0, 400);
  await pause(page, 8_000);
  await page.getByRole("button", { name: "I finished reading" }).click();

  // Quiz, then the result with WPM, comprehension and Effective WPM as separate numbers.
  await expect(page.getByRole("heading", { name: "Check your understanding" })).toBeVisible();
  await answerQuiz(page, "en-aesop-lion-and-mouse");
  await expect(page.getByRole("heading", { name: "Your result" })).toBeVisible();
  const metrics = page.locator("dl.metrics");
  await expect(metrics).toContainText("Speed");
  await expect(metrics).toContainText("Comprehension");
  await expect(metrics).toContainText("Effective WPM");
  test.info().annotations.push({ type: "result", description: (await metrics.innerText()).replace(/\s+/g, " ") });
  await metrics.scrollIntoViewIfNeeded();
  await pause(page, 4000);

  // One live AI feature: recall in your own words, with feedback from Sarvam.
  await page.getByRole("link", { name: "Go deeper: outline, analogy, recall" }).click();
  // Opening the page drafts the passage's key ideas with one Sarvam call (about 30 s), so allow longer here.
  await expect(page.getByRole("heading", { name: "Active learning" })).toBeVisible({ timeout: 120_000 });
  const keyIdeasNote = page.locator("section.activities > p[role=status]");
  test.info().annotations.push({
    type: "key-ideas",
    description: (await keyIdeasNote.count()) ? await keyIdeasNote.innerText() : "key ideas ready",
  });
  await page.getByRole("radio", { name: /Recall in your own words/ }).check();
  await page.getByRole("radio", { name: "What woke the Lion from his nap?" }).check();
  await page
    .getByLabel("Your answer")
    .fill("The little Mouse ran across the Lion's nose while he was asleep, and that woke him up.");
  await page.getByRole("button", { name: "Submit for feedback" }).click();
  const feedback = page.getByRole("heading", { name: "Feedback: Recall in your own words" });
  await expect(feedback).toBeVisible({ timeout: 60_000 });
  const level = page.getByTestId("feedback-level");
  const ok = await level.isVisible();
  test.info().annotations.push({
    type: "ai",
    description: ok
      ? `feedback ok: ${await level.innerText()}`
      : `feedback failed: ${await page.locator(".feedback-failed").innerText()}`,
  });
  await feedback.scrollIntoViewIfNeeded();
  await pause(page, 3000);
  await page.mouse.wheel(0, 400);
  await pause(page, 4000);

  // Switch to Tamil and read one passage in RSVP mode.
  await page.getByRole("link", { name: "Choose another passage" }).first().click();
  await expect(page.getByRole("heading", { name: "Choose a passage" })).toBeVisible();
  await page.getByLabel("Language").selectOption("ta");
  await page.getByLabel("Reading mode").selectOption("rsvp");
  const tamil = page.locator('a.passage-link[lang="ta"]').first();
  await expect(tamil).toBeVisible();
  await pause(page, 1500);
  await tamil.click();
  await page.getByLabel(/^Pace for this reading/).fill("250");
  await page.getByRole("button", { name: "Play" }).click();
  await pause(page, 9000);
  await page.getByRole("button", { name: "Pause" }).click();
  await pause(page, 1000);
  await page.getByRole("button", { name: "Stop and see result" }).click();
  await expect(page.getByRole("heading", { name: "Check your understanding" })).toBeVisible();
  await pause(page, 2000);

  // Switch to Hindi and open a passage in paragraph mode.
  await page.goto("/read");
  await expect(page.getByRole("heading", { name: "Choose a passage" })).toBeVisible();
  await page.getByLabel("Language").selectOption("hi");
  await page.getByLabel("Reading mode").selectOption("paragraph");
  const hindi = page.locator('a.passage-link[lang="hi"]').first();
  await expect(hindi).toBeVisible();
  await pause(page, 1500);
  await hindi.click();
  await page.getByRole("button", { name: "Start" }).click();
  await expect(page.getByTestId("passage-text")).toHaveAttribute("lang", "hi");
  await pause(page, 6000);

  // End on the dashboard.
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Hello, Reader" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Your baselines" })).toBeVisible();
  await pause(page, 4000);
});
