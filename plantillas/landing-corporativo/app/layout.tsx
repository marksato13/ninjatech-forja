import type { Metadata, Viewport } from "next";
import { sitio, verificarDestinos } from "@/contenido/cargar";
import "./globals.css";

// Se ejecuta al construir: detiene el build si hay un enlace sin destino.
verificarDestinos();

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
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  // Sin maximumScale ni userScalable: impedir el zoom rompe la accesibilidad.
};

export default function RaizDelDocumento({ children }: { children: React.ReactNode }) {
  return (
    <html lang={sitio.seo.idioma}>
      <body>
        <a className="saltar" href="#contenido">
          Saltar al contenido
        </a>

        <header>
          <p className="marca">
            <strong>{sitio.marca.nombre}</strong> <span>{sitio.marca.descriptor}</span>
          </p>
          <nav aria-label="Principal">
            <ul>
              {sitio.navegacion.map((elemento) => (
                <li key={elemento.destino}>
                  <a href={elemento.destino}>{elemento.etiqueta}</a>
                </li>
              ))}
            </ul>
          </nav>
        </header>

        <main id="contenido">{children}</main>

        <footer>
          <p>
            {sitio.pie.razonSocial ?? sitio.marca.nombre}
            {sitio.contacto.ciudad ? ` · ${sitio.contacto.ciudad}` : ""}
          </p>
          <p>
            <a href={`mailto:${sitio.contacto.correo}`}>{sitio.contacto.correo}</a>
          </p>
          {sitio.pie.enlaces.length > 0 && (
            <nav aria-label="Pie de página">
              <ul>
                {sitio.pie.enlaces.map((elemento) => (
                  <li key={elemento.destino}>
                    <a href={elemento.destino}>{elemento.etiqueta}</a>
                  </li>
                ))}
              </ul>
            </nav>
          )}
        </footer>
      </body>
    </html>
  );
}
