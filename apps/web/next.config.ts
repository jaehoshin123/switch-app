import type { NextConfig } from "next";

// 브라우저는 같은 주소의 /api로만 요청하고, Next.js가 백엔드로 넘긴다. 빌드할 때 정해진다.
// Vercel에서는 vercel.json이 먼저 백엔드로 보내서 이 값을 쓰지 않는다.
const BACKEND_URL = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

const config: NextConfig = {
  output: "standalone",
  reactStrictMode: true,
  devIndicators: false,
  turbopack: { root: __dirname },
  rewrites: async () => [{ source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` }],
};

export default config;
