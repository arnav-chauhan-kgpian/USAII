import type { NextConfig } from "next";
import path from "path";

const nextConfig: NextConfig = {
  // Standalone build → minimal self-contained server for Docker/Render.
  output: "standalone",
  outputFileTracingRoot: path.join(__dirname, "../../"),
  experimental: {
    // Allows importing from packages/ui directly
    externalDir: true,
  },
  transpilePackages: ["@sentinel/ui", "@sentinel/shared"],
  images: {
    domains: ["avatars.githubusercontent.com"],
  },
  async rewrites() {
    let apiUrl =
      process.env.NEXT_PUBLIC_API_URL ?? process.env.API_URL ?? "http://localhost:8000";
    // Render's `fromService property: host` yields a bare hostname (no scheme).
    // A rewrite destination must be an absolute URL, so add https:// if missing.
    if (!/^https?:\/\//.test(apiUrl)) {
      apiUrl = `https://${apiUrl}`;
    }
    return [
      {
        source: "/api/v1/:path*",
        destination: `${apiUrl}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
