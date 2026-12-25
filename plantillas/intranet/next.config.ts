import type { NextConfig } from "next";

/** Un poco más que el máximo de la API (10 MB), para que el rechazo lo explique ella. */
const CUERPO_MAXIMO = "12mb";

const configuracion: NextConfig = {
  reactStrictMode: true,
  // Se entra con la cuenta de la empresa: el panel no dibuja nada de claves.
  env: { ENTRADA_UNICA: "si" },
  poweredByHeader: false,
  transpilePackages: ["@forja/panel", "@forja/tokens"],
  experimental: {
    serverActions: { bodySizeLimit: CUERPO_MAXIMO },
    proxyClientMaxBodySize: CUERPO_MAXIMO,
  },
};

export default configuracion;
