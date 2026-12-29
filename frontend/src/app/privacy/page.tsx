import type { Metadata } from "next";
import Link from "next/link";
import { PublicShell } from "@/components/PublicShell";
import { publicPageMetadata } from "@/lib/seo";
import { AI_SERVICES } from "@/lib/siteContent";

export const metadata: Metadata = publicPageMetadata("privacy");

// Facts on this page come from backend/app/models.py, main.py, ai_features.py, active_learning/router.py and
// config.py (checked 2026-12-27). Update this page when those change.
// TODO(owner): a contact address for privacy and deletion requests, and a planned date for in-app account deletion.

export default function PrivacyPage() {
  return (
    <PublicShell current="/privacy">
      <main className="prose-page">
        <h1>Privacy</h1>
        <p className="tagline">
          What ORYVA stores, what it sends to Sarvam AI and when, and what you can delete. Written in plain words; last
          checked against the code on 27 December 2026.
        </p>

        <section aria-labelledby="sent-title">
          <h2 id="sent-title">What is sent to Sarvam AI</h2>
          <p>
            Reading, timing, quizzes, scores and baselines never use AI. Text or audio goes to Sarvam AI only when you
            use one of these features. Requests go from ORYVA&apos;s server; the API key is never sent to your browser.
          </p>
          <div className="table-wrap">
            <table className="data-table">
              <caption className="visually-hidden">What each Sarvam AI service receives</caption>
              <thead>
                <tr>
                  <th scope="col">Service</th>
                  <th scope="col">When</th>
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
          <p>
            Opening the activities page for a passage can ask Sarvam-105B to draft that passage&apos;s key ideas once. Only
            the passage text is sent for that. ORYVA does not control how long Sarvam keeps request data; see Sarvam
            AI&apos;s own terms.
          </p>
        </section>

        <section aria-labelledby="stored-title">
          <h2 id="stored-title">What ORYVA stores</h2>
          <ul>
            <li>
              <strong>Account:</strong> your email address and a password hash (Argon2). The password itself is never
              stored.
            </li>
            <li>
              <strong>Sign-in sessions:</strong> a hash of your session token and its expiry date.
            </li>
            <li>
              <strong>Settings:</strong> reading language, support language, goal, typography, theme, reading mode and
              target speed.
            </li>
            <li>
              <strong>Readings:</strong> passage, mode, start and finish time, active time, words read, words per minute,
              and whether translation was used.
            </li>
            <li>
              <strong>Quizzes and baselines:</strong> the options you chose, your score, comprehension, Effective WPM,
              and your baseline per language.
            </li>
            <li>
              <strong>Activities:</strong> your written answers, the transcript of a spoken answer, and the AI feedback.
            </li>
            <li>
              <strong>Listening and oral reading:</strong> when you listened, and the word counts and oral words per
              minute of an oral reading.
            </li>
            <li>
              <strong>AI usage:</strong> which service ran, its size and cost, and whether it worked. Never the text,
              audio or prompt.
            </li>
          </ul>
          <h3>Audio</h3>
          <p>
            ORYVA does not keep your voice. A spoken answer is passed to Sarvam Dictate and not saved. An oral reading is
            written to a temporary file for transcription and deleted afterwards, and its transcript is not stored.
            The only audio ORYVA keeps is speech it generated from passage or feedback text, so it can be replayed
            without a new request.
          </p>
          <h3>Translations</h3>
          <p>
            Translated sentences are cached by their text, without your account, so the same sentence is not translated
            twice.
          </p>
        </section>

        <section aria-labelledby="cookies-title">
          <h2 id="cookies-title">Daily newspaper &amp; on-server analytics</h2>
          <p>
            The <strong>Daily newspaper</strong> page reads public RSS feeds (The Hindu and BBC News) from ORYVA&apos;s
            server for headlines from the last 48 hours and highlights vocabulary words. No personal information or
            reading history is sent to news publishers.
          </p>
          <p>
            Dashboard trend lines, outlier flags, and pace tips are computed locally inside ORYVA&apos;s backend using
            lightweight statistical models (EMA and linear regression) without sending reading text or scores to any
            external analytics service.
          </p>
        </section>

        <section aria-labelledby="cookies-policy-title">
          <h2 id="cookies-policy-title">Cookies and tracking</h2>
          <p>
            ORYVA sets one first-party cookie, <code>oryva_session</code>, when you sign in. It is HttpOnly (scripts
            cannot read it), SameSite=Lax, and lasts 14 days unless the server is set up differently. ORYVA also uses{" "}
            <strong>Google Analytics 4</strong> (<code>G-6LYW7J7CSG</code>) for basic anonymous page-view and traffic
            statistics; passage text, quiz answers, and Sarvam AI requests are never sent to Google. ORYVA carries no
            advertising.
          </p>
        </section>

        <section aria-labelledby="delete-title">
          <h2 id="delete-title">How to delete your data</h2>
          <ul>
            <li>
              <strong>Sign out:</strong> logging out deletes your session on the server and removes the cookie.
              Sessions also expire by themselves after 14 days.
            </li>
            <li>
              <strong>Settings:</strong> you can change them at any time, and reset the display settings to their
              defaults.
            </li>
            <li>
              <strong>Account and history:</strong> open <strong>Settings → Delete account</strong>, enter your current
              password, and confirm. Deleting your account permanently deletes your settings, sessions, readings, quiz
              results, baselines, activity answers, listening sessions, oral readings, and AI usage records.
            </li>
          </ul>
        </section>

        <p>
          <Link href="/">Back to the home page</Link>
        </p>
      </main>
    </PublicShell>
  );
}
