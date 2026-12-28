import axe from "axe-core";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ORAL_POLL_MS } from "@/lib/aiProducts";
import { DEFAULT_SETTINGS } from "@/lib/settings";
import { GeneratedQuestions } from "./GeneratedQuestions";
import { ListenControl } from "./ListenControl";
import { QuizResultCard } from "./QuizResultCard";
import { SettingsForm } from "./SettingsForm";
import { TranslatePanel } from "./TranslatePanel";

vi.mock("next/link", () => ({
  default: ({ href, children }: { href: string; children: React.ReactNode }) => (
    <a href={href}>{children}</a>
  ),
}));

// Mock Next.js App Router for Vitest/JSDOM.
vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    refresh: vi.fn(),
    back: vi.fn(),
    forward: vi.fn(),
    prefetch: vi.fn(),
  }),
  usePathname: () => "/settings",
  useSearchParams: () => new URLSearchParams(),
}));

const fetchMock = vi.fn();

const json = (body: unknown, status = 200) =>
  Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  );

async function expectNoAxeViolations(container: HTMLElement) {
  const result = await axe.run(container, {
    rules: { region: { enabled: false } },
  });

  expect(result.violations.map((v) => v.id)).toEqual([]);
}

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("SettingsForm support language", () => {
  it("has a labelled support-language picker that explains assisted readings", async () => {
    const { container } = render(
      <SettingsForm
        initial={{
          ...DEFAULT_SETTINGS,
          support_language: "ta",
        }}
      />,
    );

    const select = screen.getByLabelText(
      "Support language (for translations)",
    ) as HTMLSelectElement;

    expect(select.value).toBe("ta");
    expect(select.options).toHaveLength(11);

    expect(
      screen.getByText(
        /marked assisted and does not count toward your baseline/,
      ),
    ).toBeTruthy();

    await expectNoAxeViolations(container);
  });
});

describe("TranslatePanel", () => {
  it("asks for a selection first, then shows the translation with its lang and the assisted notice", async () => {
    const onAssisted = vi.fn();

    render(<TranslatePanel sessionId="s1" onAssisted={onAssisted} />);

    vi.spyOn(window, "getSelection").mockReturnValue({
      toString: () => "",
    } as Selection);

    fireEvent.click(
      screen.getByRole("button", {
        name: "Translate selected sentence",
      }),
    );

    expect(
      await screen.findByText("Select a sentence in the passage first."),
    ).toBeTruthy();

    expect(fetchMock).not.toHaveBeenCalled();

    vi.spyOn(window, "getSelection").mockReturnValue({
      toString: () => "A Lion lay asleep.",
    } as Selection);

    fetchMock.mockReturnValueOnce(
      json({
        text: "एक शेर सो रहा था।",
        source_language: "en",
        target_language: "hi",
        model: "mayura:v1",
        assisted: true,
      }),
    );

    fireEvent.click(
      screen.getByRole("button", {
        name: "Translate selected sentence",
      }),
    );

    const out = await screen.findByText("एक शेर सो रहा था।");

    expect(out.getAttribute("lang")).toBe("hi");

    expect(fetchMock.mock.calls[0][0]).toBe(
      "/api/reading-sessions/s1/translate",
    );

    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({
      text: "A Lion lay asleep.",
    });

    expect(onAssisted).toHaveBeenCalled();
  });
});

describe("ListenControl", () => {
  const originalPlay = Object.getOwnPropertyDescriptor(
    HTMLMediaElement.prototype,
    "play",
  );

  const originalPause = Object.getOwnPropertyDescriptor(
    HTMLMediaElement.prototype,
    "pause",
  );

  let play: ReturnType<typeof vi.fn<() => Promise<void>>>;
  let pause: ReturnType<typeof vi.fn<() => void>>;

  beforeEach(() => {
    play = vi.fn<() => Promise<void>>().mockResolvedValue(undefined);
    pause = vi.fn<() => void>();

    Object.defineProperty(HTMLMediaElement.prototype, "play", {
      configurable: true,
      writable: true,
      value: play,
    });

    Object.defineProperty(HTMLMediaElement.prototype, "pause", {
      configurable: true,
      writable: true,
      value: pause,
    });
  });

  afterEach(() => {
    cleanup();

    if (originalPlay) {
      Object.defineProperty(
        HTMLMediaElement.prototype,
        "play",
        originalPlay,
      );
    }

    if (originalPause) {
      Object.defineProperty(
        HTMLMediaElement.prototype,
        "pause",
        originalPause,
      );
    }

    vi.restoreAllMocks();
  });

  it("loads audio once, exposes a labelled pace slider from 0.5 to 2 and has no axe violations", async () => {
    const load = vi.fn().mockResolvedValue({
      audio_key: "a".repeat(64),
      chunks: 2,
    });

    const { container } = render(
      <ListenControl label="Listen to this passage" load={load} />,
    );

    const pace = screen.getByLabelText(
      /Listening pace/,
    ) as HTMLInputElement;

    expect([pace.min, pace.max]).toEqual(["0.5", "2"]);

    fireEvent.change(pace, {
      target: { value: "1.5" },
    });

    fireEvent.click(
      screen.getByRole("button", {
        name: "Listen to this passage",
      }),
    );

    await screen.findByRole("button", { name: "Pause" });

    const audio = container.querySelector("audio")!;

    expect(audio.getAttribute("src")).toBe(
      `/api/audio/${"a".repeat(64)}/0`,
    );

    await waitFor(() => {
      expect(audio.playbackRate).toBe(1.5);
    });

    fireEvent.click(screen.getByRole("button", { name: "Pause" }));

    fireEvent.click(
      screen.getByRole("button", {
        name: "Listen to this passage",
      }),
    );

    expect(load).toHaveBeenCalledTimes(1);

    await waitFor(() => {
      expect(play).toHaveBeenCalled();
    });

    await expectNoAxeViolations(container);
  });

  it("plays once after the first click, and not again after Pause until Listen is pressed", async () => {
    const load = vi.fn().mockResolvedValue({
      audio_key: "a".repeat(64),
      chunks: 2,
    });

    render(
      <ListenControl label="Listen to this passage" load={load} />,
    );

    fireEvent.click(
      screen.getByRole("button", {
        name: "Listen to this passage",
      }),
    );

    await screen.findByRole("button", { name: "Pause" });

    await waitFor(() => {
      expect(play).toHaveBeenCalledTimes(1);
    });

    fireEvent.click(screen.getByRole("button", { name: "Pause" }));

    await screen.findByRole("button", {
      name: "Listen to this passage",
    });

    await act(() => new Promise((resolve) => setTimeout(resolve, 50)));

    expect(play).toHaveBeenCalledTimes(1);

    fireEvent.click(
      screen.getByRole("button", {
        name: "Listen to this passage",
      }),
    );

    await screen.findByRole("button", { name: "Pause" });

    await waitFor(() => {
      expect(play).toHaveBeenCalledTimes(2);
    });

    expect(load).toHaveBeenCalledTimes(1);
  });

  it("goes back to the Listen button when the browser refuses to play", async () => {
    play.mockRejectedValue(new Error("NotAllowedError"));

    const load = vi.fn().mockResolvedValue({
      audio_key: "a".repeat(64),
      chunks: 1,
    });

    render(
      <ListenControl label="Listen to this passage" load={load} />,
    );

    fireEvent.click(
      screen.getByRole("button", {
        name: "Listen to this passage",
      }),
    );

    expect(
      await screen.findByText("Press Play to start the audio."),
    ).toBeTruthy();

    expect(
      screen.getByRole("button", {
        name: "Listen to this passage",
      }),
    ).toBeTruthy();

    expect(
      screen.queryByRole("button", { name: "Pause" }),
    ).toBeNull();
  });

  it("plays the next chunk when one ends, and reports Finished after the last", async () => {
    const load = vi.fn().mockResolvedValue({
      audio_key: "a".repeat(64),
      chunks: 2,
    });

    const { container } = render(
      <ListenControl label="Listen to this passage" load={load} />,
    );

    fireEvent.click(
      screen.getByRole("button", {
        name: "Listen to this passage",
      }),
    );

    await screen.findByRole("button", { name: "Pause" });

    const audio = container.querySelector("audio")!;

    expect(audio.getAttribute("src")).toBe(
      `/api/audio/${"a".repeat(64)}/0`,
    );

    await waitFor(() => {
      expect(play).toHaveBeenCalledTimes(1);
    });

    fireEvent.ended(audio);

    await waitFor(() => {
      expect(audio.getAttribute("src")).toBe(
        `/api/audio/${"a".repeat(64)}/1`,
      );
    });

    await waitFor(() => {
      expect(play).toHaveBeenCalledTimes(2);
    });

    fireEvent.ended(audio);

    expect(await screen.findByText("Finished")).toBeTruthy();

    expect(
      screen.getByRole("button", {
        name: "Listen to this passage",
      }),
    ).toBeTruthy();
  });
});

describe("GeneratedQuestions", () => {
  it("labels each AI-drafted question with its model and as unreviewed", async () => {
    fetchMock.mockReturnValueOnce(
      json([
        {
          id: "g1",
          prompt: "What woke the Lion?",
          options: ["A", "B", "C", "D"],
          review_status: "UNREVIEWED",
          model: "glm5.3-flash",
          prompt_version: "quiz-v2-evidence",
        },
      ]),
    );

    const { container } = render(
      <GeneratedQuestions passageId="p1" language="en" />,
    );

    expect(
      await screen.findByText(/model glm5.3-flash/),
    ).toBeTruthy();

    expect(
      screen.getByText(/not part of your score/),
    ).toBeTruthy();

    await expectNoAxeViolations(container);
  });
});

describe("QuizResultCard assisted", () => {
  it("says an assisted reading is not compared with the baseline", () => {
    render(
      <QuizResultCard
        title="T"
        questions={[]}
        result={{
          reading_session_id: "s1",
          purpose: "practice",
          mode: "paragraph",
          language: "en",
          correct: 3,
          total: 4,
          accuracy: 0.75,
          wpm: 200,
          wpm_is_estimate: true,
          effective_wpm: 150,
          review: [],
          baseline: null,
          change_vs_baseline_percent: null,
          calibration: null,
          assisted: true,
        }}
        onAgain={() => undefined}
      />,
    );

    expect(
      screen.getByTestId("result-assisted").textContent,
    ).toMatch(/not compared with or used for your baseline/);
  });
});

describe("oral reading polling", () => {
  it("polls no faster than every 5 seconds", () => {
    expect(ORAL_POLL_MS).toBeGreaterThanOrEqual(5000);
    act(() => undefined);
  });
});