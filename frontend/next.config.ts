import type { NextConfig } from "next";

const config: NextConfig = {
  // 서버 없이 올릴 수 있는 정적 파일(out/)로 빌드한다.
  output: "export",
  trailingSlash: true,
  // GitHub Pages처럼 하위 경로에 올릴 때만 지정한다. 예: /switch-app
  basePath: process.env.NEXT_PUBLIC_BASE_PATH || undefined,
  reactStrictMode: true,
  devIndicators: false,
  turbopack: { root: __dirname },
};

export default config;
