import { defineConfig } from "@playwright/test";
export default defineConfig({
  use: {
    baseURL:
      process.env.PAW_PUBLIC_TEST === "1"
        ? "https://pawimpact-brown.vercel.app"
        : `http://127.0.0.1:${process.env.PAW_WEB_PORT ?? "3210"}`,
    launchOptions: { executablePath: process.env.CHROME },
  },
  expect: { timeout: process.env.PAW_PUBLIC_TEST === "1" ? 20000 : 5000 },
  timeout: 45000,
});
