import axe from "axe-core";
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Baseline, PassageDetail, PassageSummary, ReadingResult } from "@/lib/api";
import { ActiveTimer } from "@/lib/reading";
import { DEFAULT_SETTINGS } from "@/lib/settings";

let search = new URLSearchParams();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/read",
  useSearchParams: () => search,
}));
vi.mock("next/link", () => ({
  default: ({ href, children, scroll: _scroll, ...rest }: { href: string; children: ReactNode; scroll?: boolean }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

import HomePage from "@/app/page";
import LibraryPage from "@/app/library/page";
import PrivacyPage from "@/app/privacy/page";
import { BaselineSummary } from "./BaselineSummary";
import { DashboardHome } from "./DashboardHome";
import { FocusBar, scrollFraction } from "./FocusBar";
import { ParagraphReader } from "./ParagraphReader";
import { PassagePicker } from "./PassagePicker";
import { RsvpReader } from "./RsvpReader";

const PASSAGE: PassageDetail = {
  id: "en-test",
  language: "en",
  title: "Test passage",
  text: "One two three.",
  words: ["One", "two", "three."],
  word_count: 3,
  letter_count: null,
  review_status: "reviewed",
  source_title: "S",
  source_author: "A",
  source_url: "https://archive.org/details/x",
  license: "Public domain",
};

const BASELINE: Baseline = { language: "en", wpm: 200, accuracy: 0.75, effective_wpm: 150, passages_used: 3, calibrated_at: "2026-12-25T10:00:00Z" };
const READING: ReadingResult = {
  id: "r1",
  passage_id: "en-test",
  passage_title: "Test passage",
  language: "en",
  mode: "paragraph",
  started_at: "2026-12-26T10:00:00Z",
  finished_at: "2026-12-26T10:01:00Z",
  active_ms: 60_000,
  words_read: 220,
  word_count: 220,
  wpm: 220,
  wpm_is_estimate: true,
  purpose: "practice",
};

function json(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));
}

async function expectNoAxeViolations(container: HTMLElement) {
  // color-contrast needs a real layout engine; contrast is checked on the tokens in lib.test.ts.
  const results = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
}

let fetchMock: ReturnType<typeof vi.fn>;
beforeEach(() => {
  search = new URLSearchParams();
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("keyboard shortcuts while reading", () => {
  it("Space starts, pauses and resumes paragraph reading", () => {
    let now = 0;
    const timer = new ActiveTimer(() => now);
    render(<ParagraphReader passage={PASSAGE} settings={DEFAULT_SETTINGS} onDone={vi.fn()} timer={timer} />);
    fireEvent.keyDown(document.body, { key: " " });
    expect(timer.running).toBe(true);
    now = 2000;
    fireEvent.keyDown(document.body, { key: " " });
    expect(timer.running).toBe(false);
    expect(screen.getByRole("button", { name: "Resume" })).toBeTruthy();
  });

  it("Space on a focused button does not toggle twice", () => {
    const timer = new ActiveTimer(() => 0);
    render(<ParagraphReader passage={PASSAGE} settings={DEFAULT_SETTINGS} onDone={vi.fn()} timer={timer} />);
    fireEvent.keyDown(screen.getByRole("button", { name: "Start" }), { key: " " });
    expect(timer.running).toBe(false);
  });

  it("arrow keys change the RSVP pace while paused, not while playing", () => {
    vi.useFakeTimers();
    render(<RsvpReader passage={PASSAGE} settings={{ ...DEFAULT_SETTINGS, target_wpm: 200 }} onDone={vi.fn()} />);
    const slider = screen.getByLabelText(/Pace for this reading/, { selector: "input" }) as HTMLInputElement;
    fireEvent.keyDown(document.body, { key: "ArrowRight" });
    fireEvent.keyDown(document.body, { key: "ArrowUp" });
    expect(slider.value).toBe("220");
    fireEvent.keyDown(document.body, { key: "ArrowLeft" });
    expect(slider.value).toBe("210");
    fireEvent.keyDown(document.body, { key: " " });
    expect(screen.getByRole("button", { name: "Pause" })).toBeTruthy();
    fireEvent.keyDown(document.body, { key: "ArrowRight" });
    expect(slider.value).toBe("210");
  });

  it("reports RSVP progress for the focus bar", () => {
    vi.useFakeTimers();
    const onProgress = vi.fn();
    render(<RsvpReader passage={PASSAGE} settings={DEFAULT_SETTINGS} onDone={vi.fn()} onProgress={onProgress} />);
    fireEvent.click(screen.getByRole("button", { name: "Play" }));
    expect(onProgress).toHaveBeenLastCalledWith(1, 3);
  });
});

describe("FocusBar", () => {
  it("shows the shortcut hint, progress and an exit link, with no axe violations", async () => {
    const { container } = render(<FocusBar title="Test passage" lang="en" mode="rsvp" progress={{ value: 2, max: 3 }} />);
    expect(screen.getByText(/play or pause/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Exit reading" }).getAttribute("href")).toBe("/read");
    const bar = screen.getByRole("progressbar", { name: "Words shown" }) as HTMLProgressElement;
    expect([bar.value, bar.max]).toEqual([2, 3]);
    await expectNoAxeViolations(container);
  });

  it("treats a page that fits on screen as fully in view", () => {
    expect(scrollFraction(0, 800, 600)).toBe(1);
    expect(scrollFraction(0, 500, 1000)).toBe(0.5);
    expect(scrollFraction(500, 500, 1000)).toBe(1);
  });
});

describe("PassagePicker", () => {
  it("shows word count and estimated time from the target WPM on each card", async () => {
    const list: PassageSummary[] = [{ id: "p1", language: "en", title: "Long one", word_count: 400, review_status: "reviewed" }];
    fetchMock.mockReturnValueOnce(json(list));
    const { container } = render(<PassagePicker settings={{ ...DEFAULT_SETTINGS, target_wpm: 200 }} />);
    expect(await screen.findByText(/About 2 min at 200 WPM/)).toBeTruthy();
    expect(screen.getByText(/400 words/)).toBeTruthy();
    await expectNoAxeViolations(container);
  });
});

describe("Dashboard", () => {
  it("asks for calibration first when there is no baseline, with one action", async () => {
    fetchMock.mockImplementation((url: string) => (url === "/api/baselines" ? json([]) : json([])));
    const { container } = render(<DashboardHome user={{ id: "1", email: "a@example.com" }} settings={DEFAULT_SETTINGS} />);
    const card = (await screen.findByRole("heading", { name: /Set your English baseline/ })).closest("section")!;
    // The next-step card has exactly one action.
    expect(within(card).getAllByRole("link").map((a) => a.getAttribute("href"))).toEqual(["/calibrate?language=en"]);
    expect(screen.getByText(/not finished a reading yet/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Choose your first passage" })).toBeTruthy();
    await expectNoAxeViolations(container);
  });

  it("offers Continue reading with a baseline, lists sessions, and shows the speed change separately", async () => {
    fetchMock.mockImplementation((url: string) => (url === "/api/baselines" ? json([BASELINE]) : json([READING])));
    render(<DashboardHome user={{ id: "1", email: "a@example.com" }} settings={DEFAULT_SETTINGS} />);
    expect(await screen.findByRole("heading", { name: /Continue reading/ })).toBeTruthy();
    expect(screen.getByText("220 WPM (estimate)")).toBeTruthy();
    expect(screen.getByTestId("baseline-change-en").textContent).toMatch(/220 WPM, \+10% against your baseline WPM/);
    expect(screen.getByTestId("baseline-en").textContent).toMatch(/150 Effective WPM · 200 WPM · 75% comprehension/);
  });

  it("BaselineSummary uses baselines passed in, without another request", () => {
    render(<BaselineSummary initial={[BASELINE]} />);
    expect(screen.getByTestId("baseline-en")).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("public pages", () => {
  it("home: one h1, sections in order, FAQ and JSON-LD, no axe violations", async () => {
    const { container } = render(<HomePage />);
    expect(container.querySelectorAll("h1")).toHaveLength(1);
    expect(screen.getByRole("heading", { level: 2, name: "How it works" })).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2, name: "The Sarvam AI services it uses" })).toBeTruthy();
    const ld = container.querySelector('script[type="application/ld+json"]')!;
    expect(JSON.parse(ld.textContent!)[1]["@type"]).toBe("FAQPage");
    expect(container.textContent).not.toMatch(/guarantee|double your/i);
    await expectNoAxeViolations(container);
  });

  it("library: every passage has a short anchor; filters come from the query string", async () => {
    search = new URLSearchParams("length=long");
    const { container } = render(<LibraryPage />);
    expect(container.querySelectorAll("h1")).toHaveLength(1);
    expect(screen.getByRole("status").textContent).toMatch(/Showing 0 of 8 passages/);
    expect(screen.getByRole("link", { name: "All lengths" }).getAttribute("href")).toBe("/library");
    cleanup();
    search = new URLSearchParams();
    const all = render(<LibraryPage />);
    expect(all.container.querySelector("#lion-and-the-mouse")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toMatch(/Showing 8 of 8 passages/);
    const ld = all.container.querySelector('script[type="application/ld+json"]')!;
    expect(JSON.parse(ld.textContent!)["@type"]).toBe("CollectionPage");
    await expectNoAxeViolations(all.container);
  });

  it("privacy: says what is sent, stored and how to delete it, with no axe violations", async () => {
    const { container } = render(<PrivacyPage />);
    for (const name of ["What is sent to Sarvam AI", "What ORYVA stores", "How to delete your data"]) {
      expect(screen.getByRole("heading", { level: 2, name })).toBeTruthy();
    }
    await act(async () => undefined);
    await expectNoAxeViolations(container);
  });
});
