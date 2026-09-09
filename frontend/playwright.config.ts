import { defineConfig, devices } from "@playwright/test";
import { E2E_BACKEND_URL } from "./e2e/constants";

export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  fullyParallel: false,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 2 : 0,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:13000",
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command: "bash ../scripts/start-e2e-backend.sh",
      cwd: __dirname,
      url: `${E2E_BACKEND_URL}/`,
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: `KSTOCK_E2E=1 NEXT_PUBLIC_API_BASE_URL=${E2E_BACKEND_URL} npm run dev -- --hostname 127.0.0.1 -p 13000`,
      cwd: __dirname,
      url: "http://127.0.0.1:13000",
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"], channel: "chromium" },
    },
  ],
});
