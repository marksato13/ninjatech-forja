import type { Metadata } from "next";

export const metadata: Metadata = { title: "Página no encontrada" };

export default function NoEncontrada() {
  return (
    <section className="seccion">
      <div className="contenedor no-encontrada">
        <h1>Esta página no existe</h1>
        <p>Puede que la dirección esté mal escrita o que la página se haya movido.</p>
        {/* Enlace normal: /404 y / se publican como archivos sueltos. */}
        {/* eslint-disable-next-line @next/next/no-html-link-for-pages */}
        <a className="boton" data-enfasis="principal" href="/">
          Ir al inicio
        </a>
      </div>
    </section>
  );
}
