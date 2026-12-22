const port = process.env.PAW_API_PORT ?? "8210";
if (!/^\d{1,5}$/.test(port)) throw Error("Invalid local API port");
export default process.env.NEXT_PUBLIC_BROWSER_DEMO === "1" ||
process.env.PAW_EXPORT === "1"
  ? { output: "export", distDir: ".next-browser", devIndicators: false }
  : {
      devIndicators: false,
      distDir: process.env.PAW_API_PORT ? ".next-stage" : ".next",
      async headers() {
        return [
          {
            source: "/:path*",
            headers: [
              { key: "Referrer-Policy", value: "no-referrer" },
              { key: "X-Content-Type-Options", value: "nosniff" },
              { key: "X-Frame-Options", value: "DENY" },
              {
                key: "Permissions-Policy",
                value: "camera=(), microphone=(), geolocation=()",
              },
            ],
          },
        ];
      },
      async rewrites() {
        return [
          {
            source: "/v1/:path*",
            destination: `http://127.0.0.1:${port}/v1/:path*`,
          },
        ];
      },
    };
