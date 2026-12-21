import { defineConfig } from "@playwright/test";
export default defineConfig({
  use: {
    baseURL: `http://127.0.0.1:${process.env.PAW_WEB_PORT ?? "3210"}`,
    launchOptions: { executablePath: process.env.CHROME },
  },
  timeout: 45000,
});
