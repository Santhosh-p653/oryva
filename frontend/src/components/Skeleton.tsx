/** Placeholder blocks shown while a page loads, so the screen is never blank. Screen readers hear "Loading". */
export function PageSkeleton({ label = "Loading", variant = "page" }: { label?: string; variant?: "page" | "list" | "reading" }) {
  return (
    <main className="card skeleton-page" aria-busy="true">
      <p role="status" className="visually-hidden">
        {label}
      </p>
      <div aria-hidden="true">
        <div className="skeleton skeleton-title" />
        <div className="skeleton skeleton-line" />
        <div className="skeleton skeleton-line short" />
        {variant === "list" ? (
          <div className="skeleton-grid">
            <div className="skeleton skeleton-card" />
            <div className="skeleton skeleton-card" />
            <div className="skeleton skeleton-card" />
          </div>
        ) : variant === "reading" ? (
          <div className="skeleton skeleton-passage" />
        ) : (
          <div className="skeleton-grid">
            <div className="skeleton skeleton-card" />
            <div className="skeleton skeleton-card" />
          </div>
        )}
      </div>
    </main>
  );
}

/** Inline placeholder for a section inside a page that is already showing. */
export function SectionSkeleton({ label, lines = 2 }: { label: string; lines?: number }) {
  return (
    <div className="skeleton-section" aria-busy="true">
      <p role="status" className="visually-hidden">
        {label}
      </p>
      <div aria-hidden="true">
        {Array.from({ length: lines }, (_, i) => (
          <div key={i} className={`skeleton skeleton-line${i === lines - 1 ? " short" : ""}`} />
        ))}
      </div>
    </div>
  );
}
