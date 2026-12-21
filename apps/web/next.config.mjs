export default {
  devIndicators: false,
  async rewrites() {
    return [
      { source: "/v1/:path*", destination: "http://127.0.0.1:8210/v1/:path*" },
    ];
  },
};
