// Design tokens that carry text, mirrored from docs/design-guide.md. Used by the contrast test.
// Every pair here must reach 4.5:1. Add a pair whenever a new colour carries text.
export const TEXT_PAIRS: { name: string; fg: string; bg: string }[] = [
  // light
  { name: "light: text on bg", fg: "#1C1917", bg: "#FAF9F7" },
  { name: "light: text on surface", fg: "#1C1917", bg: "#FFFFFF" },
  { name: "light: text on sunken", fg: "#1C1917", bg: "#F3F1EE" },
  { name: "light: text on primary-subtle (nav current, chips, hero gradient start)", fg: "#1C1917", bg: "#EEF2FF" },
  { name: "light: muted on bg", fg: "#57534E", bg: "#FAF9F7" },
  { name: "light: muted on surface", fg: "#57534E", bg: "#FFFFFF" },
  { name: "light: muted on sunken (table headers)", fg: "#57534E", bg: "#F3F1EE" },
  { name: "light: muted on primary-subtle (hero tagline)", fg: "#57534E", bg: "#EEF2FF" },
  { name: "light: white on primary", fg: "#FFFFFF", bg: "#4F46E5" },
  { name: "light: white on secondary", fg: "#FFFFFF", bg: "#0F766E" },
  { name: "light: primary on bg", fg: "#4F46E5", bg: "#FAF9F7" },
  { name: "light: primary on surface", fg: "#4F46E5", bg: "#FFFFFF" },
  { name: "light: primary on primary-subtle (hero links)", fg: "#4F46E5", bg: "#EEF2FF" },
  { name: "light: danger on bg", fg: "#B91C1C", bg: "#FAF9F7" },
  { name: "light: danger on surface", fg: "#B91C1C", bg: "#FFFFFF" },
  { name: "light: success on surface", fg: "#15803D", bg: "#FFFFFF" },
  { name: "light: success on bg", fg: "#15803D", bg: "#FAF9F7" },
  // dark
  { name: "dark: text on bg", fg: "#E7E5E4", bg: "#0C0A09" },
  { name: "dark: text on surface", fg: "#E7E5E4", bg: "#1C1917" },
  { name: "dark: text on sunken", fg: "#E7E5E4", bg: "#141210" },
  { name: "dark: text on primary-subtle", fg: "#E7E5E4", bg: "#1E1B4B" },
  { name: "dark: muted on bg", fg: "#A8A29E", bg: "#0C0A09" },
  { name: "dark: muted on surface", fg: "#A8A29E", bg: "#1C1917" },
  { name: "dark: muted on sunken", fg: "#A8A29E", bg: "#141210" },
  { name: "dark: muted on primary-subtle", fg: "#A8A29E", bg: "#1E1B4B" },
  { name: "dark: primary on bg", fg: "#818CF8", bg: "#0C0A09" },
  { name: "dark: primary on surface", fg: "#818CF8", bg: "#1C1917" },
  { name: "dark: primary on primary-subtle", fg: "#818CF8", bg: "#1E1B4B" },
  { name: "dark: danger on bg", fg: "#F87171", bg: "#0C0A09" },
  { name: "dark: danger on surface", fg: "#F87171", bg: "#1C1917" },
  { name: "dark: success on surface", fg: "#4ADE80", bg: "#1C1917" },
  { name: "dark: dark text on primary", fg: "#0C0A09", bg: "#818CF8" },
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
