// Next 16 publica configuración plana nativa: no hace falta FlatCompat.
import nucleoWebVitals from "eslint-config-next/core-web-vitals";
import reglasTypeScript from "eslint-config-next/typescript";

const configuracion = [
  { ignores: ["servicio/**", ".next/**", "node_modules/**", "out/**", "next-env.d.ts"] },
  ...nucleoWebVitals,
  ...reglasTypeScript,
];

export default configuracion;
