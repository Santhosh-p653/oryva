import axe from "axe-core";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useState, type ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { ActivityOptions, Attempt, Evaluation } from "@/lib/activities";
import { clipContentType, outlineText } from "@/lib/activities";

vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: string; children: ReactNode }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

import { ActivityHub } from "./ActivityHub";
import { EvaluationView } from "./EvaluationView";
import { MAX_RECORDING_SECONDS, VoiceInput } from "./VoiceInput";

// ---- fixtures (synthetic) -------------------------------------------------------------------

const OPTIONS: ActivityOptions = {
  reading_session_id: "s1",
  passage_id: "en-aesop-lion-and-mouse",
  passage_title: "The Lion and the Mouse",
  language: "en",
  outline_available: true,
  key_ideas_review_status: "UNREVIEWED",
  key_ideas_error: null,
  concepts: [
    { id: "p-k4", text: "Repaying a kindness" },
    { id: "p-k5", text: "The weak helping the strong" },
  ],
  recall_questions: [{ id: "q1", prompt: "Why did the Lion let the Mouse go?" }],
  voice_available: true,
  voice_language_code: "en-IN",
};

const EVALUATION: Evaluation = {
  kind: "outline",
  language: "en",
  overall: { level: "adequate", model_level: "strong", summary: "You found the moral and the rescue." },
  coverage: [
    { reference_id: "p-k1", reference: "A kindness is never wasted.", status: "covered", note: "Clear." },
    { reference_id: "p-k2", reference: "The Lion spares the Mouse.", status: "missing", note: "" },
  ],
  strengths: [{ point: "You used the rescue as evidence.", quote: "she gnawed it until it parted" }],
  missing_concepts: [{ reference_id: "p-k2", reference: "The Lion spares the Mouse.", why_it_matters: "It sets up the repayment." }],
  misconceptions: [],
  unsupported: [{ reader_claim: "the mouse was a queen", note: "The passage does not say this." }],
  suggestions: ["Add why the Lion let the Mouse go."],
  structure: { missing_connections: ["Link the promise to the rescue."] },
  analogy: null,
  checks: { dropped_ungrounded: 1, adjustments: ["capped"] },
};

function attempt(overrides: Partial<Attempt> = {}): Attempt {
  return {
    id: "a1",
    reading_session_id: "s1",
    kind: "outline",
    question_id: null,
    concept_id: null,
    concept_text: null,
    language: "en",
    response_text: "Central idea:\nKindness is repaid.",
    input_method: "text",
    raw_transcript: null,
    dictate_degraded: null,
    revision_of: null,
    evaluation_status: "ok",
    evaluation_error: null,
    evaluation_message: null,
    evaluation: EVALUATION,
    created_at: "2026-12-26T10:00:00Z",
    ...overrides,
  };
}

function json(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));
}

async function expectNoAxeViolations(container: HTMLElement) {
  const results = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
}

// ---- fake microphone ------------------------------------------------------------------------

class FakeRecorder {
  static last: FakeRecorder | null = null;
  state: "inactive" | "recording" = "inactive";
  mimeType = "audio/webm;codecs=opus";
  ondataavailable: ((e: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  onerror: (() => void) | null = null;
  constructor(public stream: unknown) {
    FakeRecorder.last = this;
  }
  start() {
    this.state = "recording";
  }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["voice-bytes"], { type: "audio/webm" }) });
    this.onstop?.();
  }
}

function installMicrophone(getUserMedia: () => Promise<unknown>) {
  vi.stubGlobal("MediaRecorder", FakeRecorder);
  Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia }, configurable: true });
}

function fakeStream() {
  const stop = vi.fn();
  return { stream: { getTracks: () => [{ stop }] }, stop };
}

let fetchMock: ReturnType<typeof vi.fn>;
beforeEach(() => {
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
  FakeRecorder.last = null;
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
  Object.defineProperty(navigator, "mediaDevices", { value: undefined, configurable: true });
});

// ---- helpers --------------------------------------------------------------------------------

describe("activity helpers", () => {
  it("accepts only the clip types the server takes", () => {
    expect(clipContentType("audio/webm;codecs=opus")).toBe("audio/webm");
    expect(clipContentType("audio/mp4")).toBe("audio/mp4");
    expect(clipContentType("video/webm")).toBeNull();
    expect(clipContentType("")).toBeNull();
  });

  it("builds the outline text from its parts and skips empty parts", () => {
    expect(outlineText("Main", "", "Proof")).toBe("Central idea:\nMain\n\nEvidence and examples:\nProof");
    expect(outlineText(" ", "", "")).toBe("");
  });
});

// ---- voice input ----------------------------------------------------------------------------

function Harness(props: { voiceAvailable?: boolean; onVoice?: (m: unknown) => void; initial?: string }) {
  const [value, setValue] = useState(props.initial ?? "");
  return (
    <VoiceInput
      id="answer"
      label="Your answer"
      value={value}
      onChange={setValue}
      onVoice={props.onVoice}
      lang="ta"
      sessionId="s1"
      voiceAvailable={props.voiceAvailable ?? true}
    />
  );
}

describe("VoiceInput", () => {
  it("works as a plain text box when the browser cannot record", async () => {
    const { container } = render(<Harness />);
    const box = screen.getByLabelText("Your answer") as HTMLTextAreaElement;
    fireEvent.change(box, { target: { value: "typed answer" } });
    expect(box.value).toBe("typed answer");
    expect(box.getAttribute("lang")).toBe("ta");
    const record = screen.getByRole("button", { name: /speak your answer/i }) as HTMLButtonElement;
    expect(record.disabled).toBe(true);
    expect(screen.getByText(/needs a browser with microphone recording/i)).toBeTruthy();
    await expectNoAxeViolations(container);
  });

  it("says so when the language has no voice input", () => {
    installMicrophone(() => Promise.resolve(fakeStream().stream));
    render(<Harness voiceAvailable={false} />);
    expect((screen.getByRole("button", { name: /speak your answer/i }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByText(/not available for this language/i)).toBeTruthy();
  });

  it("explains a blocked microphone and keeps typing available", async () => {
    installMicrophone(() => Promise.reject(Object.assign(new Error("no"), { name: "NotAllowedError" })));
    render(<Harness />);
    fireEvent.click(screen.getByRole("button", { name: /speak your answer/i }));
    expect((await screen.findByRole("alert")).textContent).toMatch(/microphone access was blocked/i);
    const box = screen.getByLabelText("Your answer") as HTMLTextAreaElement;
    expect(box.disabled).toBe(false);
    expect(box.getAttribute("aria-describedby")).toContain("answer-error");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("reports a missing microphone", async () => {
    installMicrophone(() => Promise.reject(Object.assign(new Error("no"), { name: "NotFoundError" })));
    render(<Harness />);
    fireEvent.click(screen.getByRole("button", { name: /speak your answer/i }));
    expect((await screen.findByRole("alert")).textContent).toMatch(/no microphone was found/i);
  });

  it("records, sends the clip to our server and puts editable text in the box", async () => {
    const { stream, stop } = fakeStream();
    installMicrophone(() => Promise.resolve(stream));
    const onVoice = vi.fn();
    fetchMock.mockImplementation(() =>
      json({ text: "நெல்", transcript: "நெல் நெல்", degraded: null, language: "ta", audio_seconds: 3 }),
    );
    render(<Harness onVoice={onVoice} initial="முதல்" />);

    fireEvent.click(screen.getByRole("button", { name: /speak your answer/i }));
    const stopButton = await screen.findByRole("button", { name: /stop recording/i });
    expect(screen.getByRole("status").textContent).toMatch(/recording/i);
    fireEvent.click(stopButton);

    await waitFor(() => expect((screen.getByLabelText("Your answer") as HTMLTextAreaElement).value).toBe("முதல் நெல்"));
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/reading-sessions/s1/transcribe");
    expect(init.method).toBe("POST");
    expect(init.headers["Content-Type"]).toBe("audio/webm");
    expect(init.body).toBeInstanceOf(Blob);
    expect(JSON.stringify(init)).not.toMatch(/key/i);
    expect(onVoice).toHaveBeenCalledWith({ transcript: "நெல் நெல்", degraded: null });
    expect(screen.getByRole("status").textContent).toMatch(/check and correct/i);
    expect(stop).toHaveBeenCalled();

    const box = screen.getByLabelText("Your answer") as HTMLTextAreaElement;
    fireEvent.change(box, { target: { value: "corrected" } });
    expect(box.value).toBe("corrected");
  });

  it("stops by itself at the time limit", async () => {
    vi.useFakeTimers();
    installMicrophone(() => Promise.resolve(fakeStream().stream));
    fetchMock.mockImplementation(() => json({ text: "hello", transcript: "hello", degraded: null, language: "en", audio_seconds: 28 }));
    render(<Harness />);
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: /speak your answer/i }));
    });
    expect(FakeRecorder.last?.state).toBe("recording");
    await act(async () => {
      vi.advanceTimersByTime(MAX_RECORDING_SECONDS * 1000);
    });
    expect(FakeRecorder.last?.state).toBe("inactive");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("warns when Dictate could not tidy the text", async () => {
    installMicrophone(() => Promise.resolve(fakeStream().stream));
    fetchMock.mockImplementation(() =>
      json({ text: "um hello", transcript: "um hello", degraded: "llm_timeout", language: "en", audio_seconds: 2 }),
    );
    render(<Harness />);
    fireEvent.click(screen.getByRole("button", { name: /speak your answer/i }));
    fireEvent.click(await screen.findByRole("button", { name: /stop recording/i }));
    await waitFor(() => expect(screen.getByRole("status").textContent).toMatch(/not tidied up/i));
  });

  it("shows a transcription failure and leaves the typed text alone", async () => {
    installMicrophone(() => Promise.resolve(fakeStream().stream));
    fetchMock.mockImplementation(() =>
      json(
        { detail: "The recording could not be turned into text. Try again or type.", error: { code: "transcription_failed" } },
        502,
      ),
    );
    render(<Harness initial="my words" />);
    fireEvent.click(screen.getByRole("button", { name: /speak your answer/i }));
    fireEvent.click(await screen.findByRole("button", { name: /stop recording/i }));
    expect((await screen.findByRole("alert")).textContent).toMatch(/could not be turned into text/i);
    expect((screen.getByLabelText("Your answer") as HTMLTextAreaElement).value).toBe("my words");
  });

  it("treats silence as no speech, not as an answer", async () => {
    installMicrophone(() => Promise.resolve(fakeStream().stream));
    fetchMock.mockImplementation(() => json({ text: "", transcript: "", degraded: null, language: "en", audio_seconds: 2 }));
    render(<Harness />);
    fireEvent.click(screen.getByRole("button", { name: /speak your answer/i }));
    fireEvent.click(await screen.findByRole("button", { name: /stop recording/i }));
    expect((await screen.findByRole("alert")).textContent).toMatch(/no speech was heard/i);
  });

  it("rejects a recording format the server cannot use", async () => {
    installMicrophone(() => Promise.resolve(fakeStream().stream));
    render(<Harness />);
    fireEvent.click(screen.getByRole("button", { name: /speak your answer/i }));
    await screen.findByRole("button", { name: /stop recording/i });
    FakeRecorder.last!.mimeType = "video/x-matroska";
    fireEvent.click(screen.getByRole("button", { name: /stop recording/i }));
    expect((await screen.findByRole("alert")).textContent).toMatch(/format we cannot use/i);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

// ---- evaluation view ------------------------------------------------------------------------

describe("EvaluationView", () => {
  it("shows structured feedback beside the original answer, with no score", async () => {
    const { container } = render(<EvaluationView attempt={attempt()} onRevise={() => {}} />);
    expect(screen.getByTestId("feedback-level").textContent).toBe("Good understanding with gaps");
    expect(screen.getByText("Central idea:", { exact: false }).textContent).toContain("Kindness is repaid.");
    expect(screen.getByText("she gnawed it until it parted")).toBeTruthy();
    expect(screen.getByText("Link the promise to the rescue.")).toBeTruthy();
    expect(screen.getByText(/the mouse was a queen/)).toBeTruthy();
    expect(screen.getByText(/1 point\(s\) were removed/)).toBeTruthy();
    expect(screen.getByText(/level was lowered/)).toBeTruthy();
    expect(container.textContent).not.toMatch(/\d+\s*%|score/i);
    await expectNoAxeViolations(container);
  });

  it("shows the analogy mapping and where it breaks", async () => {
    const ev: Evaluation = {
      ...EVALUATION,
      kind: "analogy",
      coverage: [],
      missing_concepts: [],
      unsupported: [],
      structure: null,
      analogy: {
        mapping: [{ reader_part: "a seed", passage_part: "the Lion's mercy", relation_holds: false, note: "Reversed." }],
        breaks_down_at: ["A seed does not choose to repay."],
      },
    };
    const { container } = render(
      <EvaluationView attempt={attempt({ kind: "analogy", concept_text: "Repaying a kindness", evaluation: ev })} />,
    );
    expect(screen.getByRole("table")).toBeTruthy();
    expect(screen.getByText("No")).toBeTruthy();
    expect(screen.getByText("A seed does not choose to repay.")).toBeTruthy();
    await expectNoAxeViolations(container);
  });

  it("offers a retry when feedback failed and still shows the saved answer", () => {
    const onRetry = vi.fn();
    render(
      <EvaluationView
        attempt={attempt({
          evaluation_status: "failed",
          evaluation: null,
          evaluation_error: "evaluation_unavailable",
          evaluation_message: "The AI service could not give feedback right now. Your answer is saved; try again.",
        })}
        onRetry={onRetry}
      />,
    );
    expect(screen.getByRole("alert").textContent).toMatch(/your answer is saved/i);
    expect(screen.getByText("Central idea:", { exact: false })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /try getting feedback again/i }));
    expect(onRetry).toHaveBeenCalled();
  });
});

// ---- hub ------------------------------------------------------------------------------------

function route(handlers: Record<string, (init: RequestInit) => Promise<Response>>) {
  fetchMock.mockImplementation((url: string, init: RequestInit = {}) => {
    const key = `${init.method ?? "GET"} ${url}`;
    const handler = handlers[key];
    if (!handler) throw new Error(`unexpected request ${key}`);
    return handler(init);
  });
}

const BASE = "/api/reading-sessions/s1/activities";

describe("ActivityHub", () => {
  it("submits a typed outline, moves focus to the feedback and keeps the original", async () => {
    let sent: Record<string, unknown> = {};
    route({
      [`GET ${BASE}/options`]: () => json(OPTIONS),
      [`GET ${BASE}`]: () => json([]),
      [`POST ${BASE}`]: (init) => {
        sent = JSON.parse(String(init.body));
        return json(attempt({ response_text: String(sent.text) }), 201);
      },
    });
    const { container } = render(<ActivityHub sessionId="s1" />);
    await screen.findByRole("heading", { name: "Active learning" });
    expect(screen.getByText(/drafted by AI and have not been reviewed/)).toBeTruthy();
    await expectNoAxeViolations(container);

    fireEvent.click(screen.getByRole("radio", { name: /reverse outline/i }));
    const heading = await screen.findByRole("heading", { name: "Reverse outline" });
    await waitFor(() => expect(document.activeElement).toBe(heading));
    expect(container.textContent).not.toContain("never wasted"); // key ideas are not shown before submitting

    fireEvent.change(screen.getByLabelText("Central idea"), { target: { value: "Kindness is repaid." } });
    fireEvent.change(screen.getByLabelText("Evidence and examples"), { target: { value: "The mouse frees the lion." } });
    await expectNoAxeViolations(container);
    fireEvent.click(screen.getByRole("button", { name: /submit for feedback/i }));

    const feedback = await screen.findByRole("heading", { name: "Feedback: Reverse outline" });
    await waitFor(() => expect(document.activeElement).toBe(feedback));
    expect(sent).toEqual({
      kind: "outline",
      text: "Central idea:\nKindness is repaid.\n\nEvidence and examples:\nThe mouse frees the lion.",
      input_method: "text",
    });
    expect(screen.getByText(/Feedback is ready/)).toBeTruthy();
    // The answer on screen is not repeated in the earlier-answers list.
    expect(screen.queryByRole("heading", { name: "Your earlier answers" })).toBeNull();
    await expectNoAxeViolations(container);
  });

  it("asks for an answer before submitting and sends nothing", async () => {
    route({ [`GET ${BASE}/options`]: () => json(OPTIONS), [`GET ${BASE}`]: () => json([]) });
    render(<ActivityHub sessionId="s1" />);
    fireEvent.click(await screen.findByRole("radio", { name: /reverse outline/i }));
    fireEvent.click(screen.getByRole("button", { name: /submit for feedback/i }));
    expect((await screen.findByRole("alert")).textContent).toMatch(/write or say your answer/i);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("sends an analogy with the reader's own concept", async () => {
    let sent: Record<string, unknown> = {};
    route({
      [`GET ${BASE}/options`]: () => json(OPTIONS),
      [`GET ${BASE}`]: () => json([]),
      [`POST ${BASE}`]: (init) => {
        sent = JSON.parse(String(init.body));
        return json(attempt({ kind: "analogy", concept_text: "Mercy", evaluation: { ...EVALUATION, kind: "analogy" } }), 201);
      },
    });
    render(<ActivityHub sessionId="s1" />);
    fireEvent.click(await screen.findByRole("radio", { name: /analogy/i }));
    expect(screen.getByRole("radio", { name: "Repaying a kindness" })).toBeTruthy();
    fireEvent.click(screen.getByRole("radio", { name: /an idea of my own/i }));
    fireEvent.change(screen.getByLabelText(/the idea from the passage/i), { target: { value: "Mercy" } });
    fireEvent.change(screen.getByLabelText("Your analogy"), { target: { value: "Like a seed planted today." } });
    fireEvent.click(screen.getByRole("button", { name: /submit for feedback/i }));
    await screen.findByRole("heading", { name: "Feedback: Analogy" });
    expect(sent).toEqual({ kind: "analogy", text: "Like a seed planted today.", input_method: "text", concept_text: "Mercy" });
  });

  it("answers a recall question, retries a failed feedback, then revises as a new answer", async () => {
    const posts: Record<string, unknown>[] = [];
    const failed = attempt({
      id: "a9",
      kind: "recall",
      question_id: "q1",
      response_text: "He was generous.",
      evaluation_status: "failed",
      evaluation: null,
      evaluation_error: "evaluation_unavailable",
      evaluation_message: "The AI service could not give feedback right now. Your answer is saved; try again.",
    });
    route({
      [`GET ${BASE}/options`]: () => json(OPTIONS),
      [`GET ${BASE}`]: () => json([]),
      [`POST ${BASE}`]: (init) => {
        posts.push(JSON.parse(String(init.body)));
        return json(posts.length === 1 ? failed : attempt({ id: "a10", kind: "recall", revision_of: "a9" }), 201);
      },
      ["POST /api/activities/a9/evaluate"]: () =>
        json({ ...failed, evaluation_status: "ok", evaluation_error: null, evaluation_message: null, evaluation: EVALUATION }),
    });
    render(<ActivityHub sessionId="s1" />);
    fireEvent.click(await screen.findByRole("radio", { name: /recall/i }));
    fireEvent.click(screen.getByRole("radio", { name: OPTIONS.recall_questions[0].prompt }));
    fireEvent.change(screen.getByLabelText("Your answer"), { target: { value: "He was generous." } });
    fireEvent.click(screen.getByRole("button", { name: /submit for feedback/i }));

    expect((await screen.findByRole("alert")).textContent).toMatch(/your answer is saved/i);
    fireEvent.click(screen.getByRole("button", { name: /try getting feedback again/i }));
    await screen.findByTestId("feedback-level");

    fireEvent.click(screen.getByRole("button", { name: /revise my answer/i }));
    const box = (await screen.findByLabelText("Your answer")) as HTMLTextAreaElement;
    expect(box.value).toBe("He was generous.");
    fireEvent.change(box, { target: { value: "He was generous and amused." } });
    fireEvent.click(screen.getByRole("button", { name: /submit for feedback/i }));
    await waitFor(() => expect(posts).toHaveLength(2));
    expect(posts[0]).toEqual({ kind: "recall", text: "He was generous.", input_method: "text", question_id: "q1" });
    expect(posts[1]).toEqual({
      kind: "recall",
      text: "He was generous and amused.",
      input_method: "text",
      question_id: "q1",
      revision_of: "a9",
    });
    // The original answer stays readable in the earlier-answers list.
    const earlier = await screen.findByRole("heading", { name: "Your earlier answers" });
    const list = earlier.parentElement as HTMLElement;
    expect(list.textContent).toContain("He was generous.");
    await expectNoAxeViolations(document.body);
  });

  it("marks a spoken answer as voice and sends its raw transcript", async () => {
    installMicrophone(() => Promise.resolve(fakeStream().stream));
    let sent: Record<string, unknown> = {};
    route({
      [`GET ${BASE}/options`]: () => json(OPTIONS),
      [`GET ${BASE}`]: () => json([]),
      ["POST /api/reading-sessions/s1/transcribe"]: () =>
        json({ text: "He was generous.", transcript: "um he was generous", degraded: null, language: "en", audio_seconds: 3 }),
      [`POST ${BASE}`]: (init) => {
        sent = JSON.parse(String(init.body));
        return json(attempt({ kind: "recall", input_method: "voice" }), 201);
      },
    });
    render(<ActivityHub sessionId="s1" />);
    fireEvent.click(await screen.findByRole("radio", { name: /recall/i }));
    fireEvent.click(screen.getByRole("radio", { name: OPTIONS.recall_questions[0].prompt }));
    fireEvent.click(screen.getByRole("button", { name: /speak your answer/i }));
    fireEvent.click(await screen.findByRole("button", { name: /stop recording/i }));
    await waitFor(() => expect((screen.getByLabelText("Your answer") as HTMLTextAreaElement).value).toBe("He was generous."));
    fireEvent.click(screen.getByRole("button", { name: /submit for feedback/i }));
    await screen.findByRole("heading", { name: /feedback/i });
    expect(sent).toMatchObject({ input_method: "voice", raw_transcript: "um he was generous", text: "He was generous." });
  });

  it("turns outline and analogy off with a reason when key ideas are unavailable", async () => {
    route({
      [`GET ${BASE}/options`]: () =>
        json({ ...OPTIONS, outline_available: false, concepts: [], key_ideas_error: "ai_not_configured", key_ideas_review_status: null }),
      [`GET ${BASE}`]: () => json([]),
    });
    render(<ActivityHub sessionId="s1" />);
    expect(await screen.findByText(/AI feedback is not set up/)).toBeTruthy();
    const radio = (name: RegExp) => screen.getByRole("radio", { name }) as HTMLInputElement;
    expect(radio(/reverse outline/i).disabled).toBe(true);
    expect(radio(/analogy/i).disabled).toBe(true);
    expect(radio(/recall/i).disabled).toBe(false);
  });

  it("explains an unfinished session", async () => {
    route({
      [`GET ${BASE}/options`]: () =>
        json({ detail: "Finish reading before starting an activity.", error: { code: "session_not_finished" } }, 409),
      [`GET ${BASE}`]: () => json([]),
    });
    render(<ActivityHub sessionId="s1" />);
    expect((await screen.findByRole("alert")).textContent).toBe("Finish reading before starting an activity.");
  });
});
