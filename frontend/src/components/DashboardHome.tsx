"use client";

import { ArrowRight, BookOpen, Clock, Gauge, History, Target, TrendingUp } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type Baseline, type ReadingResult, type User } from "@/lib/api";
import { nextStep, recentSessions } from "@/lib/nextStep";
import { formatDuration } from "@/lib/reading";
import { LANGUAGE_NAMES, type Settings } from "@/lib/settings";
import { BaselineSummary } from "./BaselineSummary";
import { SectionSkeleton } from "./Skeleton";

type Data = { phase: "loading" } | { phase: "error" } | { phase: "ready"; baselines: Baseline[]; history: ReadingResult[] };

const MODE_LABELS = { paragraph: "Paragraph", rsvp: "One word at a time" } as const;

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

function NextStepCard({ settings, baselines, history }: { settings: Settings; baselines: Baseline[]; history: ReadingResult[] }) {
  const step = nextStep(settings.language_preference, baselines, history);
  if (step.kind === "calibrate") {
    const name = LANGUAGE_NAMES[step.language];
    return (
      <section className="card next-step" aria-labelledby="next-step-title">
        <p className="eyebrow">Next step</p>
        <h2 id="next-step-title">
          <Target size={24} strokeWidth={1.75} aria-hidden="true" /> Set your {name} baseline
        </h2>
        <p>
          Read 3 short passages at your normal pace and answer the questions after each. Later readings in {name} are
          compared with this starting point.
        </p>
        <Link href={`/calibrate?language=${step.language}`} className="btn primary">
          <span>Calibrate {name}</span>
          <ArrowRight size={20} strokeWidth={1.75} aria-hidden="true" />
        </Link>
      </section>
    );
  }
  return (
    <section className="card next-step" aria-labelledby="next-step-title">
      <p className="eyebrow">Next step</p>
      <h2 id="next-step-title">
        <BookOpen size={24} strokeWidth={1.75} aria-hidden="true" /> Continue reading
      </h2>
      {step.last ? (
        <p>
          Last reading: <span lang={step.last.language}>{step.last.passage_title}</span>
          {step.last.finished_at ? `, ${formatDate(step.last.finished_at)}` : ""}. Choose a passage to practise again.
        </p>
      ) : (
        <p>Your baseline is set. Choose a passage to practise and compare the result with it.</p>
      )}
      <Link href="/read" className="btn primary">
        <span>Choose a passage</span>
        <ArrowRight size={20} strokeWidth={1.75} aria-hidden="true" />
      </Link>
    </section>
  );
}

function ProgressChart({ history }: { history: ReadingResult[] }) {
  const points = [...history]
    .filter((r): r is ReadingResult & { wpm: number; finished_at: string } => r.wpm !== null && r.finished_at !== null)
    .sort((a, b) => new Date(a.finished_at).getTime() - new Date(b.finished_at).getTime())
    .slice(-12);

  if (points.length < 2) return null;

  const width = 560;
  const height = 160;
  const padX = 28;
  const padY = 20;
  const values = points.map((p) => Math.min(p.wpm, 1000));
  const minVal = Math.max(0, Math.floor((Math.min(...values) - 20) / 10) * 10);
  const maxVal = Math.max(minVal + 50, Math.ceil((Math.max(...values) + 20) / 10) * 10);
  const spanX = width - padX * 2;
  const spanY = height - padY * 2;
  const coords = points.map((p, i) => {
    const x = padX + (points.length === 1 ? spanX / 2 : (i / (points.length - 1)) * spanX);
    const clamped = Math.min(p.wpm, 1000);
    const y = padY + spanY - ((clamped - minVal) / (maxVal - minVal)) * spanY;
    return { x, y, raw: Math.round(p.wpm), label: formatDate(p.finished_at), title: p.passage_title };
  });
  const polyline = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  const hasCapped = points.some((p) => p.wpm > 1000);

  return (
    <section aria-labelledby="trend-title" className="card dash-section">
      <h2 id="trend-title">
        <TrendingUp size={24} strokeWidth={1.75} aria-hidden="true" /> Reading speed trend
      </h2>
      <p className="hint">
        Last {points.length} finished readings (WPM). Range: {Math.round(Math.min(...points.map((p) => p.wpm)))}–
        {Math.round(Math.max(...points.map((p) => p.wpm)))} WPM
        {hasCapped ? " (chart scale capped at 1,000 WPM so outliers stay readable)." : "."}
      </p>
      <svg
        role="img"
        aria-label={`Line chart of your last ${points.length} readings from ${coords[0].raw} WPM to ${coords[coords.length - 1].raw} WPM`}
        viewBox={`0 0 ${width} ${height}`}
        style={{ width: "100%", height: "auto", maxHeight: "190px", display: "block" }}
      >
        <line x1={padX} y1={padY} x2={width - padX} y2={padY} stroke="currentColor" strokeOpacity={0.12} />
        <line x1={padX} y1={padY + spanY / 2} x2={width - padX} y2={padY + spanY / 2} stroke="currentColor" strokeOpacity={0.12} />
        <line x1={padX} y1={padY + spanY} x2={width - padX} y2={padY + spanY} stroke="currentColor" strokeOpacity={0.2} />
        <polyline fill="none" stroke="var(--accent, #4F46E5)" strokeWidth={2.5} points={polyline} />
        {coords.map((c, i) => (
          <circle key={i} cx={c.x} cy={c.y} r={4} fill="var(--accent, #4F46E5)">
            <title>{`${c.title} (${c.label}): ${c.raw} WPM`}</title>
          </circle>
        ))}
        <text x={padX} y={padY - 6} fontSize="11" fill="currentColor" opacity={0.7}>
          {maxVal} WPM
        </text>
        <text x={padX} y={height - 4} fontSize="11" fill="currentColor" opacity={0.7}>
          {minVal} WPM
        </text>
      </svg>
    </section>
  );
}

function RecentSessions({ history }: { history: ReadingResult[] }) {
  const items = recentSessions(history, 5);
  return (
    <section aria-labelledby="recent-title" className="dash-section">
      <h2 id="recent-title">
        <History size={24} strokeWidth={1.75} aria-hidden="true" /> Recent readings
      </h2>
      {items.length === 0 ? (
        <div className="empty-state">
          <p>You have not finished a reading yet. Your last 5 readings will appear here.</p>
          <Link href="/read" className="btn">
            Choose your first passage
          </Link>
        </div>
      ) : (
        <ol className="session-list">
          {items.map((r) => (
            <li key={r.id} className="session-item">
              <span className="session-title" lang={r.language}>
                {r.passage_title}
              </span>
              <span className="session-meta muted">
                {LANGUAGE_NAMES[r.language]} · {MODE_LABELS[r.mode]}
                {r.purpose === "calibration" ? " · calibration" : ""}
                {r.assisted ? " · assisted" : ""}
                {r.finished_at ? ` · ${formatDate(r.finished_at)}` : ""}
              </span>
              <span className="session-numbers">
                <span>
                  <Gauge size={20} strokeWidth={1.75} aria-hidden="true" />{" "}
                  {r.wpm !== null ? `${Math.round(r.wpm)} WPM${r.wpm_is_estimate ? " (estimate)" : ""}` : "WPM not available"}
                </span>
                {r.active_ms !== null ? (
                  <span>
                    <Clock size={20} strokeWidth={1.75} aria-hidden="true" /> {formatDuration(r.active_ms)} active
                  </span>
                ) : null}
              </span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

/** Dashboard home: next step, recent readings and baselines, from the existing API only. */
export function DashboardHome({ user, settings }: { user: User; settings: Settings }) {
  const [data, setData] = useState<Data>({ phase: "loading" });

  useEffect(() => {
    let cancelled = false;
    Promise.all([api.baselines(), api.readingHistory()])
      .then(([baselines, history]) => !cancelled && setData({ phase: "ready", baselines, history }))
      .catch(() => !cancelled && setData({ phase: "error" }));
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main className="card dashboard">
      <h1>Welcome back</h1>
      <p className="muted">
        Signed in as {user.email}. Reading in {LANGUAGE_NAMES[settings.language_preference]}, target speed{" "}
        {settings.target_wpm} WPM.
      </p>
      {data.phase === "loading" ? <SectionSkeleton label="Loading your progress" lines={4} /> : null}
      {data.phase === "error" ? (
        <p className="error banner" role="alert">
          Could not load your progress. Reload the page to try again.
        </p>
      ) : null}
      {data.phase === "ready" ? (
        <>
          <NextStepCard settings={settings} baselines={data.baselines} history={data.history} />
          <ProgressChart history={data.history} />
          <div className="dash-grid">
            <RecentSessions history={data.history} />
            <BaselineSummary initial={data.baselines} history={data.history} />
          </div>
        </>
      ) : null}
    </main>
  );
}
