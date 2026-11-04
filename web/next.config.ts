import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Self-contained server build for a container image.
  output: "standalone",
  poweredByHeader: false,
  // Dev server only: also trust 127.0.0.1, not just localhost (Next.js blocks other origins).
  allowedDevOrigins: ["127.0.0.1"],
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },
};

export default nextConfig;
