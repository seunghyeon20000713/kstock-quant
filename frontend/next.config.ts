import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Keep Playwright's dev-server lock and build output separate from a
  // developer's normal `npm run dev` session.
  distDir: process.env.KSTOCK_E2E === "1" ? ".next-e2e" : ".next",
};

export default nextConfig;
