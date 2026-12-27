import {
  ArrowRight,
  BookOpen,
  Brain,
  ChartLine,
  Gauge,
  GraduationCap,
  Lightbulb,
  ListChecks,
  Microscope,
  ShieldCheck,
  Target,
  Zap,
  Briefcase,
} from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { JsonLd } from "@/components/JsonLd";
import { PublicShell } from "@/components/PublicShell";
import { homeJsonLd } from "@/lib/structuredData";
import { AI_SERVICES, FAQ, MEASURES, STEPS, USE_CASES } from "@/lib/siteContent";
import { publicPageMetadata } from "@/lib/seo";

export const metadata: Metadata = publicPageMetadata("home");

const USE_CASE_ICONS = { students: GraduationCap, professionals: Briefcase, researchers: Microscope } as const;
const STEP_ICONS = { calibrate: Target, read: BookOpen, quiz: ListChecks, reflect: Lightbulb } as const;
const MEASURE_ICONS = { wpm: Gauge, comprehension: Brain, effective: Zap, baseline: ChartLine } as const;

export default function HomePage() {
  return (
    <PublicShell current="/">
      <JsonLd data={homeJsonLd()} />
      <main className="home">
        <section className="hero" aria-labelledby="hero-title">
          <div className="hero-text">
            <h1 id="hero-title">Practise reading speed and comprehension together</h1>
            <p className="tagline">
              ORYVA times your reading, checks your understanding with questions, and compares each result with your
              own baseline. Speed, comprehension and Effective WPM stay separate numbers.
            </p>
            <div className="actions">
              <Link href="/register" className="btn primary">
                <span>Create an account</span>
                <ArrowRight size={20} strokeWidth={1.75} aria-hidden="true" />
              </Link>
              <Link href="/library" className="btn">
                Browse the passage library
              </Link>
            </div>
            <p className="hint">English and 10 Indian languages. No AI is used to time or score your reading.</p>
          </div>
          {/* TODO(owner): replace with a real screenshot (next/image) once the demo screens are captured. */}
          <figure className="hero-shot card" aria-labelledby="hero-shot-caption">
            <p className="eyebrow">Result screen</p>
            <p className="hero-shot-title">The Lion and the Mouse</p>
            <dl className="metrics">
              <div className="metric">
                <dt>
                  <Gauge size={24} strokeWidth={1.75} aria-hidden="true" /> Speed
                </dt>
                <dd>120 WPM</dd>
              </div>
              <div className="metric">
                <dt>
                  <Brain size={24} strokeWidth={1.75} aria-hidden="true" /> Comprehension
                </dt>
                <dd>75%</dd>
              </div>
              <div className="metric">
                <dt>
                  <Zap size={24} strokeWidth={1.75} aria-hidden="true" /> Effective WPM
                </dt>
                <dd>90</dd>
              </div>
            </dl>
            <figcaption id="hero-shot-caption" className="hint">
              Example numbers, for illustration only. Your results depend on your own reading.
            </figcaption>
          </figure>
        </section>

        <section aria-labelledby="who-title" className="home-section">
          <h2 id="who-title">Who it is for</h2>
          <ul className="tile-grid three">
            {USE_CASES.map((u) => {
              const Icon = USE_CASE_ICONS[u.id as keyof typeof USE_CASE_ICONS];
              return (
                <li key={u.id} className="card tile">
                  <Icon size={24} strokeWidth={1.75} aria-hidden="true" className="tile-icon" />
                  <h3>{u.title}</h3>
                  <p className="eyebrow">{u.who}</p>
                  <p>{u.body}</p>
                </li>
              );
            })}
          </ul>
        </section>

        <section aria-labelledby="how-title" className="home-section">
          <h2 id="how-title">How it works</h2>
          <ol className="tile-grid four steps">
            {STEPS.map((s, i) => {
              const Icon = STEP_ICONS[s.id as keyof typeof STEP_ICONS];
              return (
                <li key={s.id} className="card tile">
                  <p className="step-number" aria-hidden="true">
                    {i + 1}
                  </p>
                  <h3>
                    <Icon size={24} strokeWidth={1.75} aria-hidden="true" /> {s.title}
                  </h3>
                  <p>{s.body}</p>
                </li>
              );
            })}
          </ol>
        </section>

        <section aria-labelledby="measures-title" className="home-section">
          <h2 id="measures-title">What ORYVA measures</h2>
          <dl className="tile-grid two measures">
            {MEASURES.map((m) => {
              const Icon = MEASURE_ICONS[m.id as keyof typeof MEASURE_ICONS];
              return (
                <div key={m.id} className="card tile">
                  <dt>
                    <Icon size={24} strokeWidth={1.75} aria-hidden="true" /> {m.name}
                  </dt>
                  <dd>{m.body}</dd>
                </div>
              );
            })}
          </dl>
          <p className="hint">
            ORYVA does not promise faster reading. It shows what each reading measured, so you can judge the change
            yourself.
          </p>
        </section>

        <section aria-labelledby="ai-title" className="home-section">
          <h2 id="ai-title">The Sarvam AI services it uses</h2>
          <p>
            Optional features use services from Sarvam AI. Each runs only when you use that feature, through ORYVA&apos;s
            server; your browser never talks to Sarvam directly.
          </p>
          <div className="table-wrap">
            <table className="data-table">
              <caption className="visually-hidden">Sarvam AI services, what ORYVA uses them for, and what is sent</caption>
              <thead>
                <tr>
                  <th scope="col">Service</th>
                  <th scope="col">Used for</th>
                  <th scope="col">What is sent</th>
                </tr>
              </thead>
              <tbody>
                {AI_SERVICES.map((s) => (
                  <tr key={s.id}>
                    <th scope="row">{s.name}</th>
                    <td>{s.use}</td>
                    <td>{s.sends}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section aria-labelledby="privacy-title" className="home-section card privacy-brief">
          <h2 id="privacy-title">
            <ShieldCheck size={24} strokeWidth={1.75} aria-hidden="true" /> Privacy in brief
          </h2>
          <ul>
            <li>One sign-in cookie (HttpOnly). No analytics or advertising trackers.</li>
            <li>ORYVA does not keep your voice recordings. Written answers and AI feedback are saved to your account.</li>
            <li>Text or audio goes to Sarvam AI only when you use an AI feature.</li>
          </ul>
          <p>
            <Link href="/privacy">Read the full privacy page</Link>
          </p>
        </section>

        <section aria-labelledby="faq-title" className="home-section">
          <h2 id="faq-title">Frequently asked questions</h2>
          <div className="faq">
            {FAQ.map((f) => (
              <details key={f.question}>
                <summary>
                  <h3>{f.question}</h3>
                </summary>
                <p>{f.answer}</p>
              </details>
            ))}
          </div>
        </section>
      </main>
    </PublicShell>
  );
}
