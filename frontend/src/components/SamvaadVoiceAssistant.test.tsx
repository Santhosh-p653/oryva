import axe from "axe-core";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const sdkMocks = vi.hoisted(() => {
  const start = vi.fn().mockResolvedValue(undefined);
  const stop = vi.fn().mockResolvedValue(undefined);
  const waitForConnect = vi.fn().mockResolvedValue(true);
  const mute = vi.fn();
  const unmute = vi.fn();
  let muted = false;
  let lastOptions: Record<string, unknown> | null = null;

  class MockBrowserAudioInterface {
    constructor(public sampleRate?: number, public options?: unknown) {}
  }

  class MockConversationAgent {
    constructor(options: Record<string, unknown>) {
      lastOptions = options;
    }
    start = start;
    stop = stop;
    waitForConnect = waitForConnect;
    getInteractionId = () => "int-42";
    mute = () => {
      muted = true;
      mute();
    };
    unmute = () => {
      muted = false;
      unmute();
    };
    isMuted = () => muted;
  }

  return {
    start,
    stop,
    waitForConnect,
    mute,
    unmute,
    reset() {
      muted = false;
      lastOptions = null;
      start.mockClear().mockResolvedValue(undefined);
      stop.mockClear().mockResolvedValue(undefined);
      waitForConnect.mockClear().mockResolvedValue(true);
      mute.mockClear();
      unmute.mockClear();
    },
    getLastOptions: () => lastOptions,
    MockBrowserAudioInterface,
    MockConversationAgent,
  };
});

vi.mock("@sarvam/voice-agents-sdk/browser", () => ({
  AgentState: {
    IDLE: "idle",
    CONNECTING: "connecting",
    CONNECTED: "connected",
    LISTENING: "listening",
    SPEAKING: "speaking",
    ERROR: "error",
  },
  InteractionType: { CALL: "call", CHAT: "chat" },
  AuthenticationError: class AuthenticationError extends Error {},
  ForbiddenError: class ForbiddenError extends Error {},
  NotFoundError: class NotFoundError extends Error {},
  RateLimitError: class RateLimitError extends Error {
    retryAfter = 60;
  },
  ServerError: class ServerError extends Error {},
  BrowserAudioInterface: sdkMocks.MockBrowserAudioInterface,
  ConversationAgent: sdkMocks.MockConversationAgent,
}));

import { SamvaadVoiceAssistant } from "./SamvaadVoiceAssistant";

const json = (body: unknown, status = 200) =>
  Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));

let fetchMock: ReturnType<typeof vi.fn>;
beforeEach(() => {
  sdkMocks.reset();
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
  Object.defineProperty(window, "isSecureContext", { configurable: true, value: true });
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: { getUserMedia: vi.fn() },
  });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("SamvaadVoiceAssistant", () => {
  it("connects via backend proxy with empty apiKey, renders live transcripts, mutes, stops, and passes axe", async () => {
    fetchMock.mockReturnValueOnce(
      json({
        configured: true,
        org_id: "019f07cc-8858-7364-ae03-677a22cb40dd",
        workspace_id: "019f07cc-885e-7881-8746-ab930c558cf2",
        app_id: "Conversatio-d666aaff-42b8",
        user_identifier: "user-1",
      }),
    );

    const { container } = render(<SamvaadVoiceAssistant context="தமிழ் உரை" />);
    const startBtn = await screen.findByRole("button", { name: "Start voice conversation" });
    expect((startBtn as HTMLButtonElement).disabled).toBe(false);

    fireEvent.click(startBtn);
    await waitFor(() => expect(sdkMocks.start).toHaveBeenCalledTimes(1));

    const opts = sdkMocks.getLastOptions()!;
    expect(opts.apiKey).toBe("");
    expect(opts.baseUrl).toBe("/api/sarvam/");
    expect((opts.config as Record<string, unknown>).initial_language_name).toBe("Tamil");
    expect(((opts.config as Record<string, unknown>).agent_variables as Record<string, string>).passage_context).toBe(
      "தமிழ் உரை",
    );

    const transcriptCb = opts.transcriptCallback as (msg: { role: string; content: string }) => Promise<void>;
    const stateCb = opts.stateCallback as (next: string, prev: string) => void;
    stateCb("listening", "connected");
    await transcriptCb({ role: "user", content: "வணக்கம்" });
    await transcriptCb({ role: "bot", content: "வணக்கம்! எப்படி உதவலாம்?" });

    expect(await screen.findByText("வணக்கம்! எப்படி உதவலாம்?")).toBeTruthy();
    expect(screen.getByText("வணக்கம்").getAttribute("lang")).toBe("ta");

    fireEvent.click(screen.getByRole("button", { name: "Mute" }));
    expect(sdkMocks.mute).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole("button", { name: "Unmute" }));
    expect(sdkMocks.unmute).toHaveBeenCalledTimes(1);

    const results = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
    expect(results.violations.map((v) => v.id)).toEqual([]);

    fireEvent.click(screen.getByRole("button", { name: "Stop" }));
    await waitFor(() => expect(sdkMocks.stop).toHaveBeenCalledTimes(1));
  });

  it("shows a friendly message without leaking env var names when the server reports unconfigured", async () => {
    fetchMock.mockReturnValueOnce(
      json({ configured: false, org_id: "", workspace_id: "", app_id: "", user_identifier: "user-1" }),
    );
    render(<SamvaadVoiceAssistant />);
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).not.toMatch(/SARVAM_API_KEY|SARVAM_ORG_ID|SARVAM_WORKSPACE_ID|SARVAM_APP_ID/);
    expect((screen.getByRole("button", { name: "Start voice conversation" }) as HTMLButtonElement).disabled).toBe(true);
  });
});
