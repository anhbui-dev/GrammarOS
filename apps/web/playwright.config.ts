import { defineConfig } from "@playwright/test";

// Runs against servers you started (pnpm start + uvicorn). Writes attempts into that database.
export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/.results",
  use: { baseURL: process.env.BASE_URL ?? "http://localhost:3000", channel: "chrome" },
});
