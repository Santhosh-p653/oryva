import axe from "axe-core";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
vi.mock("@sarvam/voice-agents-sdk/browser", () => ({
  AgentState: { IDLE: "idle", CONNECTING: "connecting", CONNECTED: "connected", LISTENING: "listening", SPEAKING: "speaking", ERROR: "error" },
  InteractionType: { CALL: "call", CHAT: "chat" },
  AuthenticationError: class AuthenticationError extends Error {},
  ForbiddenError: class ForbiddenError extends Error {},
  NotFoundError: class NotFoundError extends Error {},
  RateLimitError: class RateLimitError extends Error {},
  ServerError: class ServerError extends Error {},
  BrowserAudioInterface: class BrowserAudioInterface {},
  ConversationAgent: class ConversationAgent {},
}));
import { DEFAULT_SETTINGS } from "@/lib/settings";
import { ScanTransliterateTool } from "./ScanTransliterateTool";

function json(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));
}

let fetchMock: ReturnType<typeof vi.fn>;
beforeEach(() => {
  fetchMock = vi.fn().mockImplementation((url: string) => {
    if (url === "/api/sarvam/config") {
      return json({ configured: false, org_id: "", workspace_id: "", app_id: "", user_identifier: "u1" });
    }
    return json({});
  });
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("ScanTransliterateTool", () => {
  it("extracts a document and transliterates the snippet with lang attributes and no axe violations", async () => {
    fetchMock.mockImplementation((url: string) => {
      if (url === "/api/sarvam/config") {
        return json({ configured: false, org_id: "", workspace_id: "", app_id: "", user_identifier: "u1" });
      }
      if (url.startsWith("/api/tools/doc-parse")) {
        return json({
          text: "வணக்கம் உலகம்",
          language: "ta",
          language_code: "ta-IN",
          pages: 1,
          cost_inr: 0.5,
          truncated_for_transliterate: false,
        });
      }
      return json({
        text: "vanakkam ulagam",
        source_language: "ta",
        target_language: "en",
        source_code: "ta-IN",
        target_code: "en-IN",
        characters: 13,
        cost_inr: 0.026,
      });
    });

    const { container } = render(<ScanTransliterateTool settings={{ ...DEFAULT_SETTINGS, language_preference: "ta" }} />);

    const fileInput = screen.getByLabelText(/Document file/i);
    const file = new File(["%PDF-1.4 fake"], "sample.pdf", { type: "application/pdf" });
    fireEvent.change(fileInput, { target: { files: [file] } });
    fireEvent.click(screen.getByRole("button", { name: "Extract text" }));

    expect(await screen.findByRole("heading", { name: /Extracted text \(Tamil\)/ })).toBeTruthy();
    const extracted = screen.getByText("வணக்கம் உலகம்", { selector: "p" });
    expect(extracted.getAttribute("lang")).toBe("ta");

    fireEvent.click(screen.getByRole("button", { name: "Transliterate" }));
    expect(await screen.findByRole("heading", { name: /Transliterated text \(English\)/ })).toBeTruthy();
    const transliterated = screen.getByText("vanakkam ulagam");
    expect(transliterated.getAttribute("lang")).toBe("en");

    await waitFor(() =>
      expect(fetchMock.mock.calls.filter((c) => String(c[0]).startsWith("/api/tools/"))).toHaveLength(2),
    );
    const results = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
    expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
  });

  it("validates missing file and matching languages before calling the API", async () => {
    render(<ScanTransliterateTool settings={{ ...DEFAULT_SETTINGS, language_preference: "ta" }} />);
    fireEvent.click(screen.getByRole("button", { name: "Extract text" }));
    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(fetchMock.mock.calls.filter((c) => String(c[0]).startsWith("/api/tools/"))).toHaveLength(0);

    fireEvent.change(screen.getByLabelText(/Text to transliterate/i), { target: { value: "வணக்கம்" } });
    fireEvent.change(screen.getByLabelText(/Target script/i), { target: { value: "ta" } });
    fireEvent.click(screen.getByRole("button", { name: "Transliterate" }));
    expect(await screen.findByText(/two different languages/i)).toBeTruthy();
    expect(fetchMock.mock.calls.filter((c) => String(c[0]).startsWith("/api/tools/"))).toHaveLength(0);
  });
});
