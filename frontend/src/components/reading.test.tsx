import axe from "axe-core";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { PassageDetail, ReadingResult } from "@/lib/api";
import { ActiveTimer, formatDuration, rsvpIntervalMs } from "@/lib/reading";
import { DEFAULT_SETTINGS } from "@/lib/settings";

vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: string; children: ReactNode }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

import { ParagraphReader } from "./ParagraphReader";
import { ReadingResultCard } from "./ReadingResultCard";
import { RsvpReader } from "./RsvpReader";

const PASSAGE: PassageDetail = {
  id: "en-test",
  language: "en",
  title: "Test passage",
  text: "One two three.\n\nFour five.",
  words: ["One", "two", "three.", "Four", "five."],
  word_count: 5,
  letter_count: null,
  review_status: "reviewed",
  source_title: "Test",
  source_author: "Nobody",
  source_url: "https://archive.org/details/test",
  license: "Public domain",
};

async function expectNoAxeViolations(container: HTMLElement) {
  const results = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
}

afterEach(cleanup);

describe("ActiveTimer", () => {
  it("counts only running time", () => {
    let now = 0;
    const timer = new ActiveTimer(() => now);
    timer.start();
    now = 1000;
    timer.pause();
    now = 5000; // paused, not counted
    timer.start();
    now = 6500;
    expect(timer.elapsedMs()).toBe(2500);
    timer.start(); // second start is a no-op
    now = 7000;
    timer.pause();
    timer.pause();
    expect(timer.elapsedMs()).toBe(3000);
  });

  it("computes RSVP intervals and durations", () => {
    expect(rsvpIntervalMs(300)).toBe(200);
    expect(() => rsvpIntervalMs(0)).toThrow();
    expect(formatDuration(65_400)).toBe("1:05");
  });
});

describe("ParagraphReader", () => {
  it("hides the text until Start and reports active time without pauses", () => {
    let now = 0;
    const timer = new ActiveTimer(() => now);
    const onDone = vi.fn();
    render(<ParagraphReader passage={PASSAGE} settings={DEFAULT_SETTINGS} onDone={onDone} timer={timer} />);

    expect(screen.queryByText("One two three.")).toBeNull();
    expect(screen.getByRole("button", { name: "I finished reading" })).toHaveProperty("disabled", true);

    fireEvent.click(screen.getByRole("button", { name: "Start" }));
    expect(screen.getByText("One two three.")).toBeTruthy();
    expect(screen.getByTestId("passage-text").getAttribute("lang")).toBe("en");

    now = 4000;
    fireEvent.click(screen.getByRole("button", { name: "Pause" }));
    now = 20_000;
    fireEvent.click(screen.getByRole("button", { name: "Resume" }));
    now = 21_000;
    fireEvent.click(screen.getByRole("button", { name: "I finished reading" }));
    expect(onDone).toHaveBeenCalledWith(5000);
  });

  it("pauses when the tab is hidden", () => {
    let now = 0;
    const timer = new ActiveTimer(() => now);
    render(<ParagraphReader passage={PASSAGE} settings={DEFAULT_SETTINGS} onDone={vi.fn()} timer={timer} />);
    fireEvent.click(screen.getByRole("button", { name: "Start" }));
    now = 3000;
    Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
    act(() => {
      document.dispatchEvent(new Event("visibilitychange"));
    });
    Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
    now = 60_000;
    expect(timer.running).toBe(false);
    expect(timer.elapsedMs()).toBe(3000);
    expect(screen.getByRole("button", { name: "Resume" })).toBeTruthy();
  });

  it("has no axe violations", async () => {
    const { container } = render(<ParagraphReader passage={PASSAGE} settings={DEFAULT_SETTINGS} onDone={vi.fn()} />);
    await expectNoAxeViolations(container);
  });
});

describe("RsvpReader", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("shows one word per interval and reports words shown", () => {
    let now = 0;
    const timer = new ActiveTimer(() => now);
    const onDone = vi.fn();
    render(
      <RsvpReader passage={PASSAGE} settings={{ ...DEFAULT_SETTINGS, target_wpm: 300 }} onDone={onDone} timer={timer} />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Play" }));
    expect(screen.getByTestId("rsvp-word").textContent).toBe("One");

    act(() => {
      now += 200;
      vi.advanceTimersByTime(200);
    });
    expect(screen.getByTestId("rsvp-word").textContent).toBe("two");

    fireEvent.click(screen.getByRole("button", { name: "Pause" }));
    fireEvent.click(screen.getByRole("button", { name: "Stop and see result" }));
    expect(onDone).toHaveBeenCalledWith(200, 2);
  });

  it("finishes by itself after the last word", () => {
    let now = 0;
    const timer = new ActiveTimer(() => now);
    const onDone = vi.fn();
    render(
      <RsvpReader passage={PASSAGE} settings={{ ...DEFAULT_SETTINGS, target_wpm: 600 }} onDone={onDone} timer={timer} />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Play" }));
    // One act per tick so React renders and runs effects between ticks, as in a browser.
    for (let i = 0; i < 6; i++) {
      act(() => {
        now += 100;
        vi.advanceTimersByTime(100);
      });
    }
    expect(onDone).toHaveBeenCalledTimes(1);
    // 5 words at 100 ms each: the last word gets its full interval before finishing.
    expect(onDone).toHaveBeenCalledWith(500, 5);
  });

  it("keeps the changing word away from screen readers and has no axe violations", async () => {
    vi.useRealTimers();
    const { container } = render(<RsvpReader passage={PASSAGE} settings={DEFAULT_SETTINGS} onDone={vi.fn()} />);
    expect(screen.getByTestId("rsvp-word").getAttribute("aria-hidden")).toBe("true");
    await expectNoAxeViolations(container);
  });
});

describe("ReadingResultCard", () => {
  const RESULT: ReadingResult = {
    id: "r1",
    passage_id: "en-test",
    passage_title: "Test passage",
    language: "en",
    mode: "paragraph",
    started_at: "2026-12-25T10:00:00Z",
    finished_at: "2026-12-25T10:01:00Z",
    active_ms: 60_000,
    words_read: 212,
    word_count: 212,
    wpm: 212.4,
    wpm_is_estimate: true,
    purpose: "practice",
  };

  it("labels paragraph WPM as an estimate", async () => {
    const { container } = render(<ReadingResultCard result={RESULT} onAgain={vi.fn()} />);
    expect(screen.getByTestId("result-wpm").textContent).toBe("212 WPM");
    expect(screen.getByText(/Estimate/)).toBeTruthy();
    await expectNoAxeViolations(container);
  });

  it("labels RSVP WPM as measured", () => {
    render(<ReadingResultCard result={{ ...RESULT, mode: "rsvp", wpm_is_estimate: false }} onAgain={vi.fn()} />);
    expect(screen.getByText(/Measured/)).toBeTruthy();
  });
});
