import { describe, expect, it } from "vitest";
import { contrastRatio, TEXT_PAIRS } from "./contrast";
import { DEFAULT_SETTINGS, FONT_STACKS, isLanguage, LANGUAGES, previewStyle, SAMPLE_TEXT } from "./settings";
import { validateEmail, validatePassword } from "./validation";

describe("validation", () => {
  it("rejects bad emails", () => {
    expect(validateEmail("")).toMatch(/Enter your email/);
    expect(validateEmail("nope")).toMatch(/valid email/);
    expect(validateEmail("a@b")).toMatch(/valid email/);
    expect(validateEmail(" a@example.com ")).toBeNull();
  });

  it("enforces password length 10 to 128", () => {
    expect(validatePassword("")).toBeTruthy();
    expect(validatePassword("123456789")).toMatch(/at least 10/);
    expect(validatePassword("1234567890")).toBeNull();
    expect(validatePassword("x".repeat(129))).toMatch(/at most 128/);
  });
});

describe("design tokens", () => {
  it.each(TEXT_PAIRS)("$name has contrast of at least 4.5:1", ({ fg, bg }) => {
    expect(contrastRatio(fg, bg)).toBeGreaterThanOrEqual(4.5);
  });
});

describe("typography preview style", () => {
  it("maps settings to CSS", () => {
    const style = previewStyle({ ...DEFAULT_SETTINGS, font_size: 24, line_height: 2, letter_spacing: 0.05, font_family: "serif" });
    expect(style).toEqual({ fontFamily: FONT_STACKS.serif, fontSize: "24px", lineHeight: 2, letterSpacing: "0.05em" });
  });

  it("every font stack has a generic fallback and a Tamil-capable system font", () => {
    for (const stack of Object.values(FONT_STACKS)) {
      expect(stack).toMatch(/(sans-serif|serif|monospace)$/);
    }
    expect(FONT_STACKS.system).toContain("Noto Sans Tamil");
    for (const font of ["Devanagari", "Bengali", "Telugu", "Kannada", "Malayalam", "Gujarati", "Gurmukhi", "Oriya"]) {
      expect(FONT_STACKS.system).toContain(`Noto Sans ${font}`);
    }
  });
});

describe("languages", () => {
  it("lists the same 11 codes as the backend, each with sample text", () => {
    expect(LANGUAGES.map((l) => l.code).sort()).toEqual(["bn", "en", "gu", "hi", "kn", "ml", "mr", "or", "pa", "ta", "te"]);
    for (const l of LANGUAGES) expect(SAMPLE_TEXT[l.code].length).toBeGreaterThan(20);
    expect(isLanguage("or")).toBe(true);
    expect(isLanguage("od")).toBe(false);
    expect(isLanguage(null)).toBe(false);
  });
});
