import type { NextConfig } from "next";

const configuracion: NextConfig = {
  reactStrictMode: true,

  // Una plantilla de sitio corporativo no necesita servidor: se exporta estática
  // y se publica en cualquier hosting barato del cliente. Cuando una plantilla
  // derivada necesite servidor (formularios con backend propio), quita esta línea.
  output: "export",

  typescript: {
    // Un error de tipos detiene la entrega. Nunca se ignora.
    ignoreBuildErrors: false,
  },

  // El lint corre como paso propio en CI (`pnpm lint:check`), no dentro del build.

  images: {
    // `output: export` no permite el optimizador de Next en tiempo de ejecución.
    unoptimized: true,
  },
};

export default configuracion;
