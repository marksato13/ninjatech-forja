import type { NextConfig } from "next";

const configuracion: NextConfig = {
  reactStrictMode: true,
  output: "export",
  // Solo la usa la galería, que publica varios portafolios en subcarpetas.
  basePath: process.env.RUTA_BASE ?? "",
  images: { unoptimized: true },
};

export default configuracion;
