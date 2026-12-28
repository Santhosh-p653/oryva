#!/usr/bin/env node
/**
 * Release-video post-processor for Oryva.
 *
 * 1. Finds the latest Playwright raw `.webm` recording in `videos/output/raw` (or `--input`).
 * 2. Generates a deterministic English `.srt` caption file matching `frontend/e2e/release.spec.ts`.
 * 3. Encodes a polished 1080p MP4 (`libx264`, `yuv420p`, `+faststart`, soft SRT track) into `videos/output/`.
 * 4. Optionally runs `scripts/dub_demo_video.py --yes` for Tamil dubbing when `--dub-tamil` is passed
 *    AND `SARVAM_API_KEY` is present in the environment. Never prints secrets.
 *
 * Usage:
 *   npm --prefix frontend run video:generate -- --dry-run
 *   node scripts/generate_release_video.mjs --tag v3.0 [--input path/to/video.webm] [--dub-tamil]
 */

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUTPUT_DIR = path.join(ROOT, "videos", "output");
const RAW_DIR = path.join(OUTPUT_DIR, "raw");

const DEFAULT_CAPTIONS = [
  { start: "00:00:00,000", end: "00:00:08,000", text: "Oryva — Read Faster. Understand Deeper. Remember Longer. Built for English and 10 Indian languages." },
  { start: "00:00:08,000", end: "00:00:16,000", text: "Simple sign-in and cookie-based sessions keep every reader's progress private and fast." },
  { start: "00:00:16,000", end: "00:00:26,000", text: "Tamil-first onboarding lets readers choose fonts, sizes, and reading comfort with a live preview." },
  { start: "00:00:26,000", end: "00:00:34,000", text: "Your dashboard tracks Effective WPM (WPM × comprehension) against a personal 3-passage baseline." },
  { start: "00:00:34,000", end: "00:00:44,000", text: "Switch cleanly across Hindi, English, Tamil, and 8 more Indian languages with script-aware word counting." },
  { start: "00:00:44,000", end: "00:00:54,000", text: "Pause-aware reading pairs Bulbul read-aloud, Mayura translation, Saaras v4 oral reading, and sarvam-105b feedback." },
  { start: "00:00:54,000", end: "00:01:01,000", text: "Settings configure your support language so assisted readings never distort your silent-reading baseline." },
  { start: "00:01:01,000", end: "00:01:15,000", text: "On /tools/scan: Sarvam Document AI Parse, Transliterate, Samvaad Voice Agent, and Content Studio Dubbing." },
  { start: "00:01:15,000", end: "00:01:22,000", text: "Explore curated passages in the open library. Oryva — open-source reading trainer powered by Sarvam AI." },
];

function parseArgs(argv) {
  const opts = {
    tag: process.env.RELEASE_TAG || "dev",
    input: "",
    dubTamil: false,
    dryRun: false,
    minutes: 1.0,
    record: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--dry-run") opts.dryRun = true;
    else if (arg === "--dub-tamil") opts.dubTamil = true;
    else if (arg === "--record") opts.record = true;
    else if (arg === "--tag" && argv[i + 1]) opts.tag = argv[++i];
    else if (arg === "--input" && argv[i + 1]) opts.input = argv[++i];
    else if (arg === "--minutes" && argv[i + 1]) opts.minutes = Number(argv[++i]);
    else if (arg === "--help" || arg === "-h") {
      console.log(
        "Usage: node scripts/generate_release_video.mjs [--tag v1.0.0] [--input file.webm] [--record] [--dub-tamil] [--dry-run]",
      );
      process.exit(0);
    }
  }
  if (!Number.isFinite(opts.minutes) || opts.minutes <= 0) {
    opts.minutes = 1.0;
  }
  return opts;
}

function safeTag(tag) {
  return String(tag).replace(/[^a-zA-Z0-9._-]/g, "-") || "dev";
}

function findLatestWebm(dir) {
  if (!fs.existsSync(dir)) return "";
  const hits = [];
  const walk = (current) => {
    for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
      const full = path.join(current, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.isFile() && entry.name.endsWith(".webm")) {
        hits.push({ full, mtimeMs: fs.statSync(full).mtimeMs });
      }
    }
  };
  walk(dir);
  hits.sort((a, b) => b.mtimeMs - a.mtimeMs);
  return hits[0]?.full || "";
}

function buildSrt() {
  return (
    DEFAULT_CAPTIONS.map((c, idx) => `${idx + 1}\n${c.start} --> ${c.end}\n${c.text}`).join("\n\n") + "\n"
  );
}

function checkCmd(cmd, args = ["-version"]) {
  const res = spawnSync(cmd, args, { stdio: "ignore" });
  return res.status === 0;
}

function run(cmd, args, cwd = ROOT) {
  console.log(`> ${cmd} ${args.join(" ")}`);
  const res = spawnSync(cmd, args, { cwd, stdio: "inherit" });
  if (res.status !== 0) {
    throw new Error(`Command failed (${res.status}): ${cmd}`);
  }
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  const tag = safeTag(opts.tag);
  const outMp4 = path.join(OUTPUT_DIR, `oryva-release-${tag}.mp4`);
  const outSrt = path.join(OUTPUT_DIR, `oryva-release-${tag}.en-IN.srt`);

  console.log("=== Oryva release-video pipeline ===");
  console.log(`Tag:         ${tag}`);
  console.log(`Output MP4:  ${outMp4}`);
  console.log(`Output SRT:  ${outSrt}`);
  console.log(`Tamil dub:   ${opts.dubTamil ? "requested (requires SARVAM_API_KEY)" : "disabled"}`);

  if (opts.dryRun) {
    console.log("Dry run: validated arguments and paths. No browser, ffmpeg, or Sarvam call was made.");
    return;
  }

  fs.mkdirSync(OUTPUT_DIR, { recursive: true });

  if (opts.record) {
    const pw = process.platform === "win32" ? "npx.cmd" : "npx";
    run(pw, ["playwright", "test", "-c", "playwright.release.config.ts"], path.join(ROOT, "frontend"));
  }

  const inputVideo = opts.input ? path.resolve(opts.input) : findLatestWebm(RAW_DIR);
  if (!inputVideo || !fs.existsSync(inputVideo)) {
    throw new Error(
      `No input .webm recording found (looked in ${RAW_DIR}). Pass --record or --input <path>.`,
    );
  }
  console.log(`Input video: ${inputVideo}`);

  fs.writeFileSync(outSrt, buildSrt(), "utf-8");

  const ffmpeg = process.env.FFMPEG_BIN || "ffmpeg";
  if (!checkCmd(ffmpeg, ["-version"])) {
    throw new Error(`ffmpeg not found on PATH (checked '${ffmpeg}'). Set FFMPEG_BIN or install ffmpeg.`);
  }

  run(ffmpeg, [
    "-y",
    "-i",
    inputVideo,
    "-i",
    outSrt,
    "-vf",
    "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0F172A,format=yuv420p",
    "-c:v",
    "libx264",
    "-preset",
    "medium",
    "-crf",
    "21",
    "-movflags",
    "+faststart",
    "-c:s",
    "mov_text",
    "-metadata:s:s:0",
    "language=eng",
    "-metadata",
    `title=Oryva ${tag} Release Demo`,
    outMp4,
  ]);
  console.log(`Encoded 1080p MP4: ${outMp4}`);

  if (opts.dubTamil) {
    if (!process.env.SARVAM_API_KEY || !process.env.SARVAM_API_KEY.trim()) {
      console.warn("Skipping Tamil dubbing: SARVAM_API_KEY is not set in the environment.");
      return;
    }
    const python = process.env.PYTHON_BIN || (process.platform === "win32" ? "python" : "python3");
    run(python, [
      path.join(ROOT, "scripts", "dub_demo_video.py"),
      "--input",
      outMp4,
      "--source-lang",
      "en-IN",
      "--dub-langs",
      "ta-IN",
      "--minutes",
      String(opts.minutes),
      "--video-dir",
      OUTPUT_DIR,
      "--subtitles-dir",
      OUTPUT_DIR,
      "--yes",
    ]);
  }
}

try {
  main();
} catch (err) {
  console.error(`Error: ${err instanceof Error ? err.message : String(err)}`);
  process.exit(1);
}
