/**
 * Reads the English passages for /library from content/curated/passages.json at build time.
 * That file is the source of truth (content/curated/context.md); nothing is copied into the frontend.
 * Server only: uses the file system. The page is prerendered, so the file is not needed at run time.
 */
import { readFileSync } from "node:fs";
import path from "node:path";
import { toLibrary, type LibraryPassage, type RawPassage } from "./library";

// `next build` runs in frontend/, so the repository root is one level up.
export const PASSAGES_FILE = path.join(process.cwd(), "..", "content", "curated", "passages.json");

export function loadLibrary(file: string = PASSAGES_FILE): LibraryPassage[] {
  const data = JSON.parse(readFileSync(file, "utf-8")) as { passages: RawPassage[] };
  return toLibrary(data.passages);
}
