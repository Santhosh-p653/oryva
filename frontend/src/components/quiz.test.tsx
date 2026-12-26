import axe from "axe-core";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Baseline, CalibrationProgress, PassageDetail, QuizQuestion, QuizResult } from "@/lib/api";
import { DEFAULT_SETTINGS } from "@/lib/settings";

vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: string; children: ReactNode }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

import { BaselineSummary } from "./BaselineSummary";
import { CalibrationStart } from "./CalibrationStart";
import { QuizForm } from "./QuizForm";
import { QuizResultCard } from "./QuizResultCard";
import { ReadingSession } from "./ReadingSession";

const QUESTIONS: QuizQuestion[] = [
  { id: "q1", prompt: "First question?", options: ["A1", "B1", "C1", "D1"], review_status: "draft" },
  { id: "q2", prompt: "Second question?", options: ["A2", "B2", "C2", "D2"], review_status: "draft" },
];

const BASELINE: Baseline = {
  language: "en",
  wpm: 240,
  accuracy: 0.75,
  effective_wpm: 180,
  passages_used: 3,
  calibrated_at: "2026-12-25T10:00:00Z",
};

const RESULT: QuizResult = {
  reading_session_id: "s1",
  purpose: "practice",
  mode: "paragraph",
  language: "en",
  correct: 1,
  total: 2,
  accuracy: 0.5,
  wpm: 300,
  wpm_is_estimate: true,
  effective_wpm: 150,
  review: [
    { question_id: "q1", chosen_index: 1, answer_index: 1, correct: true },
    { question_id: "q2", chosen_index: 0, answer_index: 2, correct: false },
  ],
  baseline: null,
  change_vs_baseline_percent: null,
  calibration: null,
};

function json(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));
}

async function expectNoAxeViolations(container: HTMLElement) {
  const results = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
}

let fetchMock: ReturnType<typeof vi.fn>;
beforeEach(() => {
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("QuizForm", () => {
  it("asks one question at a time and needs an answer before moving on", () => {
    const onSubmit = vi.fn();
    render(<QuizForm questions={QUESTIONS} language="en" onSubmit={onSubmit} />);
    expect(screen.getByText("Question 1 of 2")).toBeTruthy();
    expect(screen.queryByText("Second question?")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Next question" }));
    expect(screen.getByRole("alert").textContent).toMatch(/Choose an answer/);

    fireEvent.click(screen.getByLabelText("B1"));
    fireEvent.click(screen.getByRole("button", { name: "Next question" }));
    expect(screen.getByText("Second question?")).toBeTruthy();

    fireEvent.click(screen.getByLabelText("C2"));
    fireEvent.click(screen.getByRole("button", { name: "See my score" }));
    expect(onSubmit).toHaveBeenCalledWith({ q1: 1, q2: 2 });
  });

  it("keeps answers when going back and marks the question language", () => {
    render(<QuizForm questions={QUESTIONS} language="ta" onSubmit={vi.fn()} />);
    fireEvent.click(screen.getByLabelText("A1"));
    fireEvent.click(screen.getByRole("button", { name: "Next question" }));
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    expect((screen.getByLabelText("A1") as HTMLInputElement).checked).toBe(true);
    expect(screen.getByText("First question?").getAttribute("lang")).toBe("ta");
    expect(screen.getByText(/drafts and have not been reviewed/)).toBeTruthy();
  });

  it("has no axe violations", async () => {
    const { container } = render(<QuizForm questions={QUESTIONS} language="en" onSubmit={vi.fn()} />);
    await expectNoAxeViolations(container);
  });
});

describe("QuizResultCard", () => {
  it("shows accuracy, Effective WPM and the correct answers", async () => {
    const { container } = render(<QuizResultCard result={RESULT} questions={QUESTIONS} title="T" onAgain={vi.fn()} />);
    expect(screen.getByTestId("result-accuracy").textContent).toBe("50% (1 of 2)");
    expect(screen.getByTestId("result-effective").textContent).toBe("150");
    expect(screen.getByText("C2")).toBeTruthy(); // correct answer to q2
    expect(screen.getByText("A2")).toBeTruthy(); // what the reader chose
    expect(screen.queryByTestId("result-change")).toBeNull();
    await expectNoAxeViolations(container);
  });

  it("compares with the baseline and says the result is early", () => {
    render(
      <QuizResultCard
        result={{ ...RESULT, baseline: BASELINE, change_vs_baseline_percent: -16.7 }}
        questions={QUESTIONS}
        title="T"
        onAgain={vi.fn()}
      />,
    );
    const text = screen.getByTestId("result-change").textContent ?? "";
    expect(text).toMatch(/-16.7% against your baseline of 180/);
    expect(text).toMatch(/Early result/);
  });

  it("explains why RSVP is not compared", () => {
    render(
      <QuizResultCard result={{ ...RESULT, mode: "rsvp", baseline: BASELINE }} questions={QUESTIONS} title="T" onAgain={vi.fn()} />,
    );
    expect(screen.getByText(/not compared with your baseline/)).toBeTruthy();
  });

  it("links to the next calibration passage until the baseline is set", () => {
    const calibration: CalibrationProgress = { language: "en", needed: 3, done: 1, next_passage_id: "p2", baseline: null };
    const { rerender } = render(
      <QuizResultCard result={{ ...RESULT, purpose: "calibration", calibration }} questions={QUESTIONS} title="T" onAgain={vi.fn()} />,
    );
    expect(screen.getByText("Calibration: 1 of 3 passages done.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Next calibration passage" }).getAttribute("href")).toBe(
      "/read/p2?mode=paragraph&purpose=calibration",
    );

    rerender(
      <QuizResultCard
        result={{ ...RESULT, purpose: "calibration", calibration: { ...calibration, done: 3, baseline: BASELINE } }}
        questions={QUESTIONS}
        title="T"
        onAgain={vi.fn()}
      />,
    );
    expect(screen.getByText(/English baseline is set/)).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Next calibration passage" })).toBeNull();
  });
});

describe("CalibrationStart", () => {
  it("shows progress and links to the next passage in paragraph mode", async () => {
    fetchMock.mockReturnValueOnce(json({ language: "ta", needed: 3, done: 1, next_passage_id: "ta-x", baseline: null }));
    const { container } = render(<CalibrationStart language="ta" />);
    expect((await screen.findByTestId("calibration-progress")).textContent).toBe("1 of 3 passages done.");
    expect(fetchMock.mock.calls[0][0]).toBe("/api/calibration/ta");
    expect(screen.getByRole("link", { name: "Read the next passage" }).getAttribute("href")).toBe(
      "/read/ta-x?mode=paragraph&purpose=calibration",
    );
    expect(screen.queryByText(/provisional/)).toBeNull();
    await expectNoAxeViolations(container);
  });
});

describe("BaselineSummary", () => {
  it("lists each language separately", async () => {
    fetchMock.mockReturnValueOnce(json([BASELINE]));
    const { container } = render(<BaselineSummary />);
    expect((await screen.findByTestId("baseline-en")).textContent).toMatch(/180 Effective WPM/);
    expect(screen.getAllByText("Not calibrated yet")).toHaveLength(10); // 11 languages, English calibrated
    expect(screen.getByRole("link", { name: "Calibrate Tamil" }).getAttribute("href")).toBe("/calibrate?language=ta");
    expect(screen.getByRole("link", { name: "Calibrate Odia" }).getAttribute("href")).toBe("/calibrate?language=or");
    await expectNoAxeViolations(container);
  });
});

describe("ReadingSession", () => {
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

  it("goes from reading to the quiz to the result", async () => {
    let now = 0;
    vi.spyOn(performance, "now").mockImplementation(() => now);
    fetchMock.mockImplementation((url: string, init?: RequestInit) => {
      if (url === "/api/passages/en-test") return json(PASSAGE);
      if (url === "/api/passages/en-test/questions") return json(QUESTIONS);
      if (url === "/api/reading-sessions") {
        expect(JSON.parse(String(init?.body))).toEqual({ passage_id: "en-test", mode: "paragraph", purpose: "calibration" });
        return json({ id: "s1" }, 201);
      }
      if (url === "/api/reading-sessions/s1/finish") return json({ id: "s1", wpm: 300 });
      if (url === "/api/reading-sessions/s1/quiz") {
        expect(JSON.parse(String(init?.body))).toEqual({ answers: { q1: 1, q2: 0 } });
        return json(RESULT, 201);
      }
      throw new Error(`unexpected ${url}`);
    });

    render(<ReadingSession passageId="en-test" mode="paragraph" settings={DEFAULT_SETTINGS} purpose="calibration" />);
    expect(await screen.findByText(/Calibration reading/)).toBeTruthy();
    fireEvent.click(await screen.findByRole("button", { name: "Start" }));
    now = 5000;
    fireEvent.click(screen.getByRole("button", { name: "I finished reading" }));

    fireEvent.click(await screen.findByLabelText("B1"));
    fireEvent.click(screen.getByRole("button", { name: "Next question" }));
    fireEvent.click(screen.getByLabelText("A2"));
    fireEvent.click(screen.getByRole("button", { name: "See my score" }));

    await waitFor(() => expect(screen.getByTestId("result-effective").textContent).toBe("150"));
  });
});
