import { describe, expect, it } from "vitest";
import type { Baseline, ReadingResult } from "./api";
import { estimatedReadingMs, estimateLabel, formatEstimate } from "./estimate";
import { countWords, lengthTag, slugify, toLibrary } from "./library";
import { changePercent, comparableReading, nextStep, recentSessions } from "./nextStep";
import { nextPace, readerShortcut } from "./shortcuts";

const BASE: Baseline = { language: "en", wpm: 200, accuracy: 0.75, effective_wpm: 150, passages_used: 3, calibrated_at: "2026-12-25T10:00:00Z" };

function reading(id: string, finished: string | null, extra: Partial<ReadingResult> = {}): ReadingResult {
  return {
    id,
    passage_id: "p",
    passage_title: `Passage ${id}`,
    language: "en",
    mode: "paragraph",
    started_at: "2026-12-25T09:00:00Z",
    finished_at: finished,
    active_ms: 60_000,
    words_read: 200,
    word_count: 200,
    wpm: 220,
    wpm_is_estimate: true,
    purpose: "practice",
    ...extra,
  };
}

describe("next step", () => {
  it("asks to calibrate when the reading language has no baseline", () => {
    expect(nextStep("en", [], [])).toEqual({ kind: "calibrate", language: "en" });
    expect(nextStep("ta", [BASE], [])).toEqual({ kind: "calibrate", language: "ta" });
  });

  it("offers to continue reading once a baseline exists, with the latest finished reading", () => {
    const history = [reading("old", "2026-12-25T10:00:00Z"), reading("new", "2026-12-26T10:00:00Z"), reading("open", null)];
    const step = nextStep("en", [BASE], history);
    expect(step.kind).toBe("continue");
    expect(step.kind === "continue" && step.last?.id).toBe("new");
    expect(nextStep("en", [BASE], [])).toEqual({ kind: "continue", last: null });
  });

  it("lists the last 5 finished sessions, newest first", () => {
    const history = Array.from({ length: 7 }, (_, i) => reading(`r${i}`, `2026-12-2${i}T10:00:00Z`));
    expect(recentSessions(history).map((r) => r.id)).toEqual(["r6", "r5", "r4", "r3", "r2"]);
  });

  it("compares only paragraph practice readings that were not assisted", () => {
    const history = [
      reading("rsvp", "2026-12-27T10:00:00Z", { mode: "rsvp" }),
      reading("assisted", "2026-12-26T12:00:00Z", { assisted: true }),
      reading("cal", "2026-12-26T11:00:00Z", { purpose: "calibration" }),
      reading("ok", "2026-12-26T10:00:00Z", { wpm: 230 }),
    ];
    expect(comparableReading("en", history)?.id).toBe("ok");
    expect(comparableReading("ta", history)).toBeNull();
    expect(changePercent(230, 200)).toBe(15);
    expect(changePercent(180, 240)).toBe(-25);
    expect(changePercent(100, 0)).toBeNull();
  });
});

describe("estimated time", () => {
  it("is words divided by target WPM", () => {
    expect(estimatedReadingMs(400, 200)).toBe(120_000);
    expect(formatEstimate(120_000)).toBe("About 2 min");
    expect(formatEstimate(30_000)).toBe("Under 1 min");
    expect(estimateLabel(190, 200)).toBe("Under 1 min at 200 WPM");
    expect(estimateLabel(500, 200)).toBe("About 3 min at 200 WPM");
    expect(() => estimatedReadingMs(100, 0)).toThrow();
    expect(() => estimatedReadingMs(-1, 200)).toThrow();
  });
});

describe("reading shortcuts", () => {
  const body = document.createElement("div");
  const button = document.createElement("button");
  const input = document.createElement("input");

  it("maps Space to pause or resume, and arrows to pace in RSVP only", () => {
    expect(readerShortcut({ key: " ", target: body }, "paragraph")).toBe("toggle");
    expect(readerShortcut({ key: " ", target: body }, "rsvp")).toBe("toggle");
    expect(readerShortcut({ key: "ArrowRight", target: body }, "rsvp")).toBe("faster");
    expect(readerShortcut({ key: "ArrowUp", target: body }, "rsvp")).toBe("faster");
    expect(readerShortcut({ key: "ArrowLeft", target: body }, "rsvp")).toBe("slower");
    expect(readerShortcut({ key: "ArrowDown", target: body }, "rsvp")).toBe("slower");
    expect(readerShortcut({ key: "ArrowRight", target: body }, "paragraph")).toBeNull();
  });

  it("leaves focused controls, text fields and modified keys alone", () => {
    expect(readerShortcut({ key: " ", target: button }, "rsvp")).toBeNull();
    expect(readerShortcut({ key: "ArrowRight", target: input }, "rsvp")).toBeNull();
    expect(readerShortcut({ key: " ", ctrlKey: true, target: body }, "rsvp")).toBeNull();
  });

  it("changes pace in steps of 10 within the range", () => {
    expect(nextPace(200, "faster", 50, 1000)).toBe(210);
    expect(nextPace(200, "slower", 50, 1000)).toBe(190);
    expect(nextPace(1000, "faster", 50, 1000)).toBe(1000);
    expect(nextPace(50, "slower", 50, 1000)).toBe(50);
  });
});

describe("library helpers", () => {
  it("counts words without standalone punctuation and makes short anchors", () => {
    // A, Lion, lay, asleep., "Spare, me!" (the dash alone is not a word)
    expect(countWords("A Lion — lay asleep.\n\n\"Spare me!\"")).toBe(6);
    expect(slugify("The Fox and the Grapes")).toBe("fox-and-the-grapes");
    expect(lengthTag(199)).toBe("short");
    expect(lengthTag(200)).toBe("medium");
    expect(lengthTag(400)).toBe("long");
  });

  it("keeps English passages only and gives each a unique anchor", () => {
    const raw = (id: string, language: string, title: string) => ({
      id,
      language,
      title,
      text: "one two three",
      source_title: "The Aesop for Children, with pictures by Milo Winter (Rand McNally, 1919)",
      source_author: "Aesop",
      source_url: "https://archive.org/details/x",
      license: "Public domain",
    });
    const out = toLibrary([raw("a", "en", "The Fox"), raw("b", "ta", "நரி"), raw("c", "en", "The Fox")]);
    expect(out.map((p) => p.slug)).toEqual(["fox", "fox-2"]);
    expect(out[0].source).toBe("The Aesop for Children");
  });
});
