import Link from "next/link";

export default function Welcome() {
  return (
    <main className="card narrow hero">
      <h1>Oryva</h1>
      <p className="tagline">Read Faster. Understand Deeper. Remember Longer.</p>
      <div className="actions" style={{ justifyContent: "center" }}>
        <Link href="/register" className="btn primary">
          Get started
        </Link>
        <Link href="/login" className="btn">
          Log in
        </Link>
      </div>
    </main>
  );
}
