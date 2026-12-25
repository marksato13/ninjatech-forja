import { FONDO, variablesDeMarca } from "@forja/tokens/marca";
import type { Metadata, Viewport } from "next";
import { Atkinson_Hyperlegible_Next } from "next/font/google";
import { sitio } from "@/contenido/cargar";
import "@forja/panel/panel.css";
import "./crm.css";

// Se descarga al construir y se sirve desde el propio sitio.
const fuente = Atkinson_Hyperlegible_Next({ subsets: ["latin"], variable: "--fuente-cargada" });

export const metadata: Metadata = {
  title: { default: sitio.nombre, template: `%s · ${sitio.nombre}` },
  // Sin icono hasta tener el logotipo del cliente: así el navegador no pide uno que no existe.
  icons: { icon: "data:," },
  // Es un sistema privado: no debe aparecer en buscadores.
  robots: { index: false, follow: false },
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: FONDO };

export default function Raiz({ children }: LayoutProps<"/">) {
  return (
    <html lang="es-PE" data-densidad="alta" className={fuente.variable} style={variablesDeMarca(sitio.colores)}>
      <body>{children}</body>
    </html>
  );
}
