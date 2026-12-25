// Design tokens that carry text, mirrored from docs/design-guide.md. Used by the contrast test.
export const TEXT_PAIRS: { name: string; fg: string; bg: string }[] = [
  { name: "light: text on bg", fg: "#0F172A", bg: "#FFFFFF" },
  { name: "light: muted on bg", fg: "#475569", bg: "#FFFFFF" },
  { name: "light: muted on surface", fg: "#475569", bg: "#F8FAFC" },
  { name: "light: white on primary", fg: "#FFFFFF", bg: "#4F46E5" },
  { name: "light: white on secondary", fg: "#FFFFFF", bg: "#0F766E" },
  { name: "light: primary on bg", fg: "#4F46E5", bg: "#FFFFFF" },
  { name: "light: danger on bg", fg: "#B91C1C", bg: "#FFFFFF" },
  { name: "light: success on bg", fg: "#15803D", bg: "#FFFFFF" },
  { name: "dark: text on bg", fg: "#E5E7EB", bg: "#0B0F19" },
  { name: "dark: muted on bg", fg: "#9CA3AF", bg: "#0B0F19" },
  { name: "dark: muted on surface", fg: "#9CA3AF", bg: "#111827" },
  { name: "dark: primary on bg", fg: "#818CF8", bg: "#0B0F19" },
  { name: "dark: danger on bg", fg: "#F87171", bg: "#0B0F19" },
  { name: "dark: dark text on primary", fg: "#0B0F19", bg: "#818CF8" },
];

function channel(v: number): number {
  const s = v / 255;
  return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
}

function luminance(hex: string): number {
  const n = parseInt(hex.slice(1), 16);
  return 0.2126 * channel((n >> 16) & 255) + 0.7152 * channel((n >> 8) & 255) + 0.0722 * channel(n & 255);
}

export function contrastRatio(fg: string, bg: string): number {
  const [a, b] = [luminance(fg), luminance(bg)].sort((x, y) => y - x);
  return (a + 0.05) / (b + 0.05);
}
