import { FONDO, variablesDeMarca } from "@forja/tokens/marca";
import type { Metadata, Viewport } from "next";
import { Atkinson_Hyperlegible_Next } from "next/font/google";
import { Cabecera } from "@/componentes/Cabecera";
import { Pie } from "@/componentes/Pie";
import { sitio, verificarDestinos } from "@/contenido/cargar";
import "./globals.css";

// Se ejecuta al construir: detiene el build si hay un enlace sin destino.
verificarDestinos();

// Se descarga al construir y se sirve desde el propio sitio.
const fuente = Atkinson_Hyperlegible_Next({
  subsets: ["latin"],
  variable: "--fuente-cargada",
});

export const metadata: Metadata = {
  metadataBase: new URL(sitio.seo.url),
  title: {
    default: sitio.seo.titulo,
    template: `%s · ${sitio.marca.nombre}`,
  },
  description: sitio.seo.descripcion,
  openGraph: {
    title: sitio.seo.titulo,
    description: sitio.seo.descripcion,
    url: sitio.seo.url,
    siteName: sitio.marca.nombre,
    locale: sitio.seo.idioma.replace("-", "_"),
    type: "website",
    ...(sitio.seo.imagenCompartir && { images: [sitio.seo.imagenCompartir] }),
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: FONDO,
  // Sin maximumScale ni userScalable: impedir el zoom rompe la accesibilidad.
};

export default function RaizDelDocumento({ children }: { children: React.ReactNode }) {
  return (
    <html lang={sitio.seo.idioma} className={fuente.variable} style={variablesDeMarca(sitio.marca.colores)}>
      <body>
        <a className="saltar" href="#contenido">
          Saltar al contenido
        </a>
        <Cabecera />
        <main id="contenido" tabIndex={-1}>
          {children}
        </main>
        <Pie />
      </body>
    </html>
  );
}
