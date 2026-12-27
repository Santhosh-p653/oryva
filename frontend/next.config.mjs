/** @type {import('next').NextConfig} */
const backend = process.env.ORYVA_BACKEND_URL || "http://localhost:8000";

const nextConfig = {
  reactStrictMode: true,
  // AI requests (key ideas, feedback) can take over 30 s, the proxy's default limit, which turned them into 500s.
  experimental: { proxyTimeout: 120_000 },
  // The browser talks to one origin; Next forwards /api to FastAPI. The session cookie stays first-party.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend}/api/:path*` }];
  },
};

export default nextConfig;
