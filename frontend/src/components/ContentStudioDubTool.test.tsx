import axe from "axe-core";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DEFAULT_SETTINGS } from "@/lib/settings";
import { ContentStudioDubTool } from "./ContentStudioDubTool";

function json(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));
}

let fetchMock: ReturnType<typeof vi.fn>;
beforeEach(() => {
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("ContentStudioDubTool", () => {
  it("validates missing file and matching languages before calling the API", async () => {
    render(<ContentStudioDubTool settings={{ ...DEFAULT_SETTINGS, language_preference: "en" }} />);

    fireEvent.click(screen.getByRole("button", { name: "Start dubbing" }));
    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();

    const fileInput = screen.getByLabelText(/Video or audio file/i);
    fireEvent.change(fileInput, { target: { files: [new File(["mp4"], "clip.mp4", { type: "video/mp4" })] } });
    fireEvent.change(screen.getByLabelText(/Target language/i), { target: { value: "en" } });
    fireEvent.click(screen.getByRole("button", { name: "Start dubbing" }));
    expect(await screen.findByText(/two different languages/i)).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("starts a dubbing job, polls until completed, renders downloads, and passes axe", async () => {
    fetchMock
      .mockImplementationOnce(() =>
        json(
          {
            job_id: "dub-42",
            status: "queued",
            source_language: "en",
            target_language: "ta",
            source_code: "en-IN",
            target_code: "ta-IN",
            exports: ["video", "srt"],
          },
          202,
        ),
      )
      .mockImplementationOnce(() =>
        json({
          job_id: "dub-42",
          status: "completed",
          progress: 100,
          exports: [
            {
              export_type: "video",
              target_language: "ta-IN",
              status: "completed",
              download_url: "https://download.example/ta.mp4",
            },
            {
              export_type: "srt",
              target_language: "ta-IN",
              status: "completed",
              download_url: "https://download.example/ta.srt",
            },
          ],
        }),
      );

    vi.useFakeTimers({ shouldAdvanceTime: true });
    const { container } = render(<ContentStudioDubTool settings={{ ...DEFAULT_SETTINGS, language_preference: "en" }} />);

    fireEvent.change(screen.getByLabelText(/Video or audio file/i), {
      target: { files: [new File(["fake-mp4"], "demo.mp4", { type: "video/mp4" })] },
    });
    fireEvent.click(screen.getByRole("button", { name: "Start dubbing" }));

    expect(await screen.findByRole("heading", { name: /Dubbing job: dub-42/ })).toBeTruthy();
    await vi.advanceTimersByTimeAsync(5000);

    await waitFor(() => expect(screen.getByRole("link", { name: /Download VIDEO \(ta-IN\)/i })).toBeTruthy());
    expect(screen.getByRole("link", { name: /Download SRT \(ta-IN\)/i })).toBeTruthy();
    expect(fetchMock).toHaveBeenCalledTimes(2);

    vi.useRealTimers();
    const results = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
    expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
  });
});
