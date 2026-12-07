import type { NextConfig } from "next";

const API = process.env.API_ORIGIN ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // the Docker image sets NEXT_OUTPUT=standalone; local `next start` keeps the normal output
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
  // Cache Components hangs on the Workers runtime (setTimeout/cross-request promises), so the Cloudflare build turns it off
  cacheComponents: !process.env.NEXT_CF,
  partialPrefetching: !process.env.NEXT_CF,
  reactCompiler: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // Same-origin proxy to FastAPI: the session cookie stays first-party, no CORS.
  rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${API}/api/v1/:path*` }];
  },
};

export default nextConfig;
