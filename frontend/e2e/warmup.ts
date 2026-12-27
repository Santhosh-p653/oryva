// Playwright global setup for the demo: request every route once so `next dev` compiles them
// before the recording starts. No browser, so nothing here appears in the video.
const ROUTES = ["/", "/login", "/register", "/onboarding", "/dashboard", "/read", "/read/warmup", "/calibrate", "/settings", "/activities/warmup"];

export default async function warmup() {
  for (const route of ROUTES) {
    try {
      await fetch(`http://localhost:3000${route}`, { signal: AbortSignal.timeout(240_000) });
    } catch {
      // A slow or failed warm-up only makes the first visit slower; the demo still runs.
    }
  }
}
