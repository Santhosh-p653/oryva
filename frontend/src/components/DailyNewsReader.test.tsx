import axe from "axe-core";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DailyNewsReader } from "./DailyNewsReader";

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
});

describe("DailyNewsReader", () => {
  it("renders today/yesterday headlines, filters by section, adjusts text size, shows vocab chips, and passes axe", async () => {
    fetchMock.mockReturnValueOnce(
      json({
        updated_at: "2026-12-28T10:00:00Z",
        window_hours: 48,
        sections: ["India", "Science"],
        failed_feeds: 0,
        items: [
          {
            id: "s1",
            title: "Solar desalination breakthrough cuts energy costs",
            summary: "Researchers developed a resilient coastal desalination module.",
            section: "Science",
            source: "The Hindu",
            url: "https://example.org/science-1",
            published_at: "2026-12-28T08:00:00Z",
            day_label: "Today",
            vocabulary: ["desalination", "breakthrough", "resilient"],
            word_count: 14,
          },
          {
            id: "i1",
            title: "National rail corridor expands regional access",
            summary: "Improved infrastructure connects rural districts faster.",
            section: "India",
            source: "BBC News",
            url: "https://example.org/india-1",
            published_at: "2026-12-27T18:00:00Z",
            day_label: "Yesterday",
            vocabulary: ["infrastructure", "corridor"],
            word_count: 12,
          },
        ],
      }),
    );

    const { container } = render(<DailyNewsReader />);
    expect(await screen.findByText(/Solar desalination breakthrough/i)).toBeTruthy();
    expect(screen.getByText("desalination")).toBeTruthy();
    expect(screen.getByText("Today")).toBeTruthy();
    expect(screen.getByText("Yesterday")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Science" }));
    expect(screen.getByText(/Solar desalination/i)).toBeTruthy();
    expect(screen.queryByText(/National rail corridor/i)).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Increase text size" }));
    expect(screen.getByText("19px")).toBeTruthy();

    const results = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
    expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
  });
});
