/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Never auto-redirect trailing slashes — doing so on a proxied /api/* route
  // collides with FastAPI's own slash redirect and creates a redirect loop
  // that drops the Authorization header (causing phantom 401s / login flicker).
  skipTrailingSlashRedirect: true,
  // Proxy API calls to the FastAPI backend during development so the frontend
  // can use same-origin relative paths (no CORS surprises).
  async rewrites() {
    const backend = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
    return [{ source: "/api/:path*", destination: `${backend}/api/:path*` }];
  },
};

export default nextConfig;
