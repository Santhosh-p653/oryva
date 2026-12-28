"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { validateEmail, validatePassword } from "@/lib/validation";
import { Field } from "./Field";

type Mode = "login" | "register";

const COPY = {
  login: { title: "Welcome back", action: "Log in", other: "Need an account?", otherLink: "/register", otherLabel: "Create one" },
  register: { title: "Create your account", action: "Create account", other: "Already registered?", otherLink: "/login", otherLabel: "Log in" },
} as const;

/** `nextPath` is the private page the reader asked for before signing in. The caller passes only safe paths. */
export function AuthForm({ mode, nextPath }: { mode: Mode; nextPath?: string }) {
  const router = useRouter();
  const copy = COPY[mode];
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showResetHelp, setShowResetHelp] = useState(false);
  const [errors, setErrors] = useState<{ email?: string | null; password?: string | null; form?: string | null }>({});
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const next = {
      email: validateEmail(email),
      // On login the server gives a generic error, so only require a value here.
      password: mode === "register" ? validatePassword(password) : password ? null : "Enter your password.",
    };
    setErrors(next);
    if (next.email || next.password) return;

    setBusy(true);
    try {
      const call = mode === "register" ? api.register : api.login;
      await call(email.trim(), password);
      if (mode === "register") {
        router.push("/onboarding");
      } else {
        const settings = await api.getSettings();
        router.push(settings.onboarding_completed ? nextPath ?? "/dashboard" : "/onboarding");
      }
    } catch (err) {
      setErrors({ form: err instanceof ApiError ? err.message : "Could not reach the server. Try again." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="card narrow">
      <h1>{copy.title}</h1>
      <form onSubmit={onSubmit} noValidate aria-label={copy.action}>
        {errors.form ? (
          <p className="error banner" role="alert">
            {errors.form}
          </p>
        ) : null}
        <Field
          id="email"
          label="Email address"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={errors.email}
        />
        <Field
          id="password"
          label="Password"
          type="password"
          autoComplete={mode === "register" ? "new-password" : "current-password"}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={errors.password}
          hint={mode === "register" ? "Use at least 10 characters." : undefined}
        />
        <button type="submit" className="btn primary" disabled={busy}>
          {busy ? "Please wait" : copy.action}
        </button>
      </form>
      {mode === "login" ? (
        <div style={{ marginTop: "0.75rem" }}>
          <button
            type="button"
            className="btn ghost"
            aria-expanded={showResetHelp}
            onClick={() => setShowResetHelp((v) => !v)}
          >
            Forgot password?
          </button>
          {showResetHelp ? (
            <p className="hint" role="note">
              Automatic email password reset is not enabled on this server yet. Contact the person running this ORYVA
              server to reset your account, or create a new account.
            </p>
          ) : null}
        </div>
      ) : null}
      <p className="muted">
        {copy.other} <Link href={copy.otherLink}>{copy.otherLabel}</Link>
      </p>
    </main>
  );
}
