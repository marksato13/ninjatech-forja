import type { NextConfig } from "next";

const configuracion: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  transpilePackages: ["@forja/panel", "@forja/tokens"],
};

export default configuracion;
