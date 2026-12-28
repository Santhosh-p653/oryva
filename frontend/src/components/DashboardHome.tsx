"use client";

import { ArrowRight, BarChart3, BookOpen, Clock, Gauge, History, Sparkles, Target, TrendingUp } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type AnalyticsInsights, type Baseline, type ReadingResult, type User } from "@/lib/api";
import { nextStep, recentSessions } from "@/lib/nextStep";
import { formatDuration } from "@/lib/reading";
import { LANGUAGE_NAMES, type Language, type Settings } from "@/lib/settings";
import { BaselineSummary } from "./BaselineSummary";
import { SectionSkeleton } from "./Skeleton";

type Data =
  | { phase: "loading" }
  | { phase: "error" }
  | { phase: "ready"; baselines: Baseline[]; history: ReadingResult[]; insights: AnalyticsInsights | null };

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

function InsightsPanel({ insights }: { insights: AnalyticsInsights }) {
  if (typeof insights.total_sessions !== "number" || insights.total_sessions === 0) return null;
  const slope = typeof insights.trend_slope_wpm === "number" ? insights.trend_slope_wpm : 0;
  const slopeLabel = slope > 0 ? `+${slope.toFixed(1)} WPM` : `${slope.toFixed(1)} WPM`;

  return (
    <section aria-labelledby="insights-title" className="dash-section">
      <h2 id="insights-title">
        <Sparkles size={24} strokeWidth={1.75} aria-hidden="true" /> Smart insights
      </h2>
      <div className="kpi-grid">
        <div className="kpi-card">
          <span className="kpi-label">Readings</span>
          <strong className="kpi-value">{insights.total_sessions}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Words read</span>
          <strong className="kpi-value">{insights.total_words_read.toLocaleString()}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Active time</span>
          <strong className="kpi-value">{insights.total_active_minutes.toFixed(1)} min</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Trend / session</span>
          <strong className="kpi-value">{slopeLabel}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Avg accuracy</span>
          <strong className="kpi-value">
            {insights.mean_accuracy !== null ? `${Math.round(insights.mean_accuracy * 100)}%` : "—"}
          </strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Next predicted</span>
          <strong className="kpi-value">
            {insights.predicted_next_wpm !== null ? `${Math.round(insights.predicted_next_wpm)} WPM` : "—"}
          </strong>
        </div>
      </div>
      <p className="recommendation-box" role="note">
        <strong>Coach tip:</strong> {insights.recommendation}
        {insights.outliers_flagged > 0
          ? ` (${insights.outliers_flagged} unusually fast outlier${insights.outliers_flagged === 1 ? "" : "s"} excluded from trend math.)`
          : ""}
      </p>
    </section>
  );
}

function SpeedTrendChart({ insights, history }: { insights: AnalyticsInsights | null; history: ReadingResult[] }) {
  const series =
    insights && Array.isArray(insights.series) && insights.series.length >= 2
      ? insights.series
      : [...history]
          .filter((r): r is ReadingResult & { wpm: number; finished_at: string } => r.wpm !== null && r.finished_at !== null)
          .sort((a, b) => new Date(a.finished_at).getTime() - new Date(b.finished_at).getTime())
          .slice(-12)
          .map((r) => ({
            id: r.id,
            title: r.passage_title,
            finished_at: r.finished_at,
            wpm: r.wpm,
            ema_wpm: null as number | null,
            accuracy: null as number | null,
            effective_wpm: null as number | null,
            is_outlier: r.wpm > 1000,
          }));

  if (series.length < 2) return null;

  const width = 560;
  const height = 190;
  const padX = 44;
  const padY = 24;
  const values = series.map((p) => Math.min(p.wpm, 1000));
  const minVal = Math.max(0, Math.floor((Math.min(...values) - 25) / 10) * 10);
  const maxVal = Math.max(minVal + 50, Math.ceil((Math.max(...values) + 25) / 10) * 10);
  const spanX = width - padX - 20;
  const spanY = height - padY * 2;
  const xAt = (i: number) => padX + (i / (series.length - 1)) * spanX;
  const yAt = (v: number) => padY + spanY - ((Math.min(v, 1000) - minVal) / (maxVal - minVal)) * spanY;

  const rawLine = series.map((p, i) => `${xAt(i).toFixed(1)},${yAt(p.wpm).toFixed(1)}`).join(" ");
  const areaPath = `M ${xAt(0).toFixed(1)},${(padY + spanY).toFixed(1)} L ${series
    .map((p, i) => `${xAt(i).toFixed(1)},${yAt(p.wpm).toFixed(1)}`)
    .join(" L ")} L ${xAt(series.length - 1).toFixed(1)},${(padY + spanY).toFixed(1)} Z`;
  const emaPoints = series
    .map((p, i) => (p.ema_wpm !== null ? `${xAt(i).toFixed(1)},${yAt(p.ema_wpm).toFixed(1)}` : null))
    .filter((v): v is string => v !== null)
    .join(" ");

  return (
    <section aria-labelledby="trend-title" className="card chart-card">
      <h2 id="trend-title">
        <TrendingUp size={22} strokeWidth={1.75} aria-hidden="true" /> Reading speed & smoothed trend
      </h2>
      <p className="hint">
        Last {series.length} readings. Solid line = smoothed trend (EMA); dots = raw WPM
        {series.some((s) => s.is_outlier) ? " (amber = outlier, scale capped at 1,000 WPM)." : "."}
      </p>
      <svg
        role="img"
        aria-label={`Line chart of your last ${series.length} readings from ${Math.round(series[0].wpm)} WPM to ${Math.round(series[series.length - 1].wpm)} WPM`}
        viewBox={`0 0 ${width} ${height}`}
        className="dash-svg"
      >
        <defs>
          <linearGradient id="oryva-wpm-area" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--color-primary, #4f46e5)" stopOpacity="0.22" />
            <stop offset="100%" stopColor="var(--color-primary, #4f46e5)" stopOpacity="0.0" />
          </linearGradient>
        </defs>
        {[0, 0.5, 1].map((t) => {
          const y = padY + spanY * t;
          const label = Math.round(maxVal - (maxVal - minVal) * t);
          return (
            <g key={t}>
              <line x1={padX} y1={y} x2={width - 20} y2={y} stroke="currentColor" strokeOpacity={0.12} />
              <text x={padX - 6} y={y + 4} textAnchor="end" fontSize="11" fill="currentColor" opacity={0.7}>
                {label}
              </text>
            </g>
          );
        })}
        <path d={areaPath} fill="url(#oryva-wpm-area)" />
        <polyline fill="none" stroke="var(--color-primary, #4f46e5)" strokeWidth={1.75} strokeOpacity={0.55} points={rawLine} />
        {emaPoints ? (
          <polyline fill="none" stroke="var(--color-secondary, #0f766e)" strokeWidth={2.75} points={emaPoints} />
        ) : null}
        {series.map((p, i) => (
          <circle
            key={p.id}
            cx={xAt(i)}
            cy={yAt(p.wpm)}
            r={p.is_outlier ? 5 : 4}
            fill={p.is_outlier ? "var(--color-warning, #b45309)" : "var(--color-primary, #4f46e5)"}
          >
            <title>{`${p.title} (${formatDate(p.finished_at)}): ${Math.round(p.wpm)} WPM${p.is_outlier ? " [outlier]" : ""}`}</title>
          </circle>
        ))}
      </svg>
    </section>
  );
}

function AccuracyBarChart({ insights }: { insights: AnalyticsInsights | null }) {
  const quizPoints = insights && Array.isArray(insights.series) ? insights.series.filter((p) => p.accuracy !== null).slice(-8) : [];
  if (quizPoints.length === 0) return null;

  const width = 560;
  const height = 190;
  const padX = 40;
  const padY = 22;
  const spanX = width - padX - 20;
  const spanY = height - padY * 2;
  const slot = spanX / quizPoints.length;
  const barW = Math.min(38, slot * 0.62);

  return (
    <section aria-labelledby="accuracy-title" className="card chart-card">
      <h2 id="accuracy-title">
        <BarChart3 size={22} strokeWidth={1.75} aria-hidden="true" /> Comprehension by session
      </h2>
      <p className="hint">Quiz accuracy (%) across your last {quizPoints.length} quizzes.</p>
      <svg
        role="img"
        aria-label={`Bar chart showing comprehension accuracy across your last ${quizPoints.length} quizzes`}
        viewBox={`0 0 ${width} ${height}`}
        className="dash-svg"
      >
        {[0, 0.5, 1].map((t) => {
          const y = padY + spanY * t;
          return (
            <g key={t}>
              <line x1={padX} y1={y} x2={width - 20} y2={y} stroke="currentColor" strokeOpacity={0.12} />
              <text x={padX - 6} y={y + 4} textAnchor="end" fontSize="11" fill="currentColor" opacity={0.7}>
                {Math.round((1 - t) * 100)}%
              </text>
            </g>
          );
        })}
        {quizPoints.map((p, i) => {
          const pct = p.accuracy ?? 0;
          const barH = Math.max(4, pct * spanY);
          const x = padX + i * slot + (slot - barW) / 2;
          const y = padY + spanY - barH;
          return (
            <g key={p.id}>
              <rect
                x={x}
                y={y}
                width={barW}
                height={barH}
                rx={6}
                fill={pct >= 0.75 ? "var(--color-secondary, #0f766e)" : "var(--color-warning, #b45309)"}
              >
                <title>{`${p.title}: ${Math.round(pct * 100)}% comprehension${p.effective_wpm !== null ? ` · ${Math.round(p.effective_wpm)} Eff. WPM` : ""}`}</title>
              </rect>
              <text x={x + barW / 2} y={y - 5} textAnchor="middle" fontSize="11" fill="currentColor">
                {Math.round(pct * 100)}%
              </text>
            </g>
          );
        })}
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

/** Dashboard home: next step, lightweight ML insights (with per-language filter), multi-chart analytics, recent readings, and baselines. */
export function DashboardHome({ user, settings }: { user: User; settings: Settings }) {
  const [data, setData] = useState<Data>({ phase: "loading" });
  const [insightLang, setInsightLang] = useState<Language | "all">("all");

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      api.baselines(),
      api.readingHistory(),
      api.analyticsInsights().catch(() => null),
    ])
      .then(([baselines, history, insights]) => !cancelled && setData({ phase: "ready", baselines, history, insights }))
      .catch(() => !cancelled && setData({ phase: "error" }));
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleInsightLangChange(next: Language | "all") {
    setInsightLang(next);
    try {
      const updated = await api.analyticsInsights(next === "all" ? undefined : next);
      setData((prev) => (prev.phase === "ready" ? { ...prev, insights: updated } : prev));
    } catch {
      /* keep prior insights on transient error */
    }
  }

  const usedLanguages =
    data.phase === "ready"
      ? Array.from(new Set(data.history.map((r) => r.language)))
      : [];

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
          {usedLanguages.length > 1 ? (
            <div className="field" style={{ maxWidth: "260px", marginTop: "1rem" }}>
              <label htmlFor="insight-language">Insights &amp; chart language</label>
              <select
                id="insight-language"
                value={insightLang}
                onChange={(e) => void handleInsightLangChange(e.target.value as Language | "all")}
              >
                <option value="all">All languages</option>
                {usedLanguages.map((code) => (
                  <option key={code} value={code}>
                    {LANGUAGE_NAMES[code]}
                  </option>
                ))}
              </select>
            </div>
          ) : null}
          {data.insights ? <InsightsPanel insights={data.insights} /> : null}
          <div className="charts-grid">
            <SpeedTrendChart insights={data.insights} history={data.history} />
            <AccuracyBarChart insights={data.insights} />
          </div>
          <div className="dash-grid">
            <RecentSessions history={data.history} />
            <BaselineSummary initial={data.baselines} history={data.history} />
          </div>
        </>
      ) : null}
    </main>
  );
}
