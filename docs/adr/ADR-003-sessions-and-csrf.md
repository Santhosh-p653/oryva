# ADR-003: Sessions and CSRF protection

Status: Accepted (Phase 1). Date: 2026-12-25.

## Context

Users sign in from a Next.js frontend to a FastAPI backend. Tokens must not live in JavaScript or local storage.

## Decision

- Server-side sessions. Login creates a random 32-byte token, sent as the `oryva_session` cookie: `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` when `ORYVA_COOKIE_SECURE=true`. Default lifetime 14 days.
- Only the SHA-256 hash of the token is stored (`auth_sessions.token_hash`), so a database leak does not expose live sessions. Logout deletes the row.
- The browser calls `/api/*` on the Next.js origin, which forwards to FastAPI. The cookie stays first-party.
- CSRF: `SameSite=Lax` plus an `Origin` check. Every POST, PUT, PATCH and DELETE must carry an `Origin` header in `ORYVA_ALLOWED_ORIGINS`, or the request gets 403.
- Passwords: argon2 (`argon2-cffi` defaults), 10 to 128 characters. Login returns the same 401 message for an unknown email and a wrong password, and verifies against a dummy hash for unknown emails to reduce timing differences.
- Rate limits, in memory: register 5 per minute per client address (not per email, so new emails do not reset it); login 10 per minute per client address and email.

## Consequences

- Simple and revocable. Needs a database lookup per request.
- The in-memory rate limiter resets on restart and does not work across several processes (technical debt; move to a shared store in Phase 8).
- Behind a proxy, `ORYVA_ALLOWED_ORIGINS` must list the public origin.
