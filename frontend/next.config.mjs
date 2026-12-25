/** @type {import('next').NextConfig} */
const backend = process.env.ORYVA_BACKEND_URL || "http://localhost:8000";

const nextConfig = {
  reactStrictMode: true,
  // The browser talks to one origin; Next forwards /api to FastAPI. The session cookie stays first-party.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend}/api/:path*` }];
  },
};

export default nextConfig;
