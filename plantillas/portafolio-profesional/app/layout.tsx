import type { Metadata, Viewport } from "next";
import { Albert_Sans, Barlow, Familjen_Grotesk, Jost, Literata, Sofia_Sans_Semi_Condensed } from "next/font/google";
import { FONDOS } from "@/contenido/disenos";
import { sitio } from "@/contenido/sitio";
import "@/estilos/todos.css";

// Sin precarga: cada portafolio usa una sola, y el navegador descarga solo esa.
const carta = Literata({ subsets: ["latin"], preload: false, variable: "--f-carta" });
const consulta = Albert_Sans({ subsets: ["latin"], preload: false, variable: "--f-consulta" });
const ficha = Barlow({ subsets: ["latin"], weight: ["400", "600"], preload: false, variable: "--f-ficha" });
const corte = Sofia_Sans_Semi_Condensed({ subsets: ["latin"], preload: false, variable: "--f-corte" });
const lamina = Jost({ subsets: ["latin"], preload: false, variable: "--f-lamina" });
const indice = Familjen_Grotesk({ subsets: ["latin"], preload: false, variable: "--f-indice" });
const fuentes = [carta, consulta, ficha, corte, lamina, indice].map((f) => f.variable).join(" ");

const { persona, seo, ejemplo, diseno, acento } = sitio;
const color = (acento ?? "#1b1c22").slice(1);
const inicial = encodeURIComponent(persona.nombre.charAt(0).toUpperCase());
const icono = `data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' fill='%23${color}'/><text x='16' y='23' text-anchor='middle' font-family='sans-serif' font-weight='700' font-size='20' fill='white'>${inicial}</text></svg>`;
const titulo = `${persona.nombre}, ${persona.profesion.toLowerCase()} en ${persona.ciudad}`;

export const metadata: Metadata = {
  metadataBase: new URL(seo.url),
  title: titulo,
  description: seo.descripcion,
  icons: { icon: icono },
  openGraph: { title: titulo, description: seo.descripcion, url: seo.url, locale: "es_PE", type: "profile" },
  ...(ejemplo && { robots: { index: false } }),
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: FONDOS[diseno] };

export default function Raiz({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es-PE" className={fuentes} data-diseno={diseno} style={acento ? ({ "--acento": acento } as React.CSSProperties) : undefined}>
      <body>
        <a className="saltar" href="#contenido">
          Saltar al contenido
        </a>
        {ejemplo && (
          <aside className="aviso" aria-label="Aviso">
            Ejemplo con persona, trabajos y datos ficticios.
          </aside>
        )}
        {children}
      </body>
    </html>
  );
}
