import { dia } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { Buscador } from "@forja/panel/componentes/Buscador";
import { buscar } from "@/lib/datos";

export const metadata: Metadata = { title: "Buscar" };

export default async function Buscar({ searchParams }: PageProps<"/buscar">) {
  const { q } = await searchParams;
  const texto = typeof q === "string" ? q.trim().slice(0, 100) : "";
  const r = texto.length >= 2 ? await buscar(texto) : null;
  const total = r ? r.personas.length + r.documentos.length + r.comunicados.length : 0;
  return (
    <>
      <header className="titulo">
        <h1>Buscar</h1>
      </header>
      <Buscador ruta="/buscar" etiqueta="Buscar personas, documentos o comunicados" obligatorio key={texto} valor={texto} />
      {r && total === 0 && (
        <p role="status">
          No hay nada con «{texto}». Pruebe con menos palabras.
        </p>
      )}
      {r && r.personas.length > 0 && (
        <section aria-labelledby="personas">
          <h2 id="personas">Personas</h2>
          <ul className="ramas">
            {r.personas.map((p) => (
              <li key={p.id}>
                <Link href={`/personas/${p.id}`}>{p.nombre}</Link>
                <p>
                  {[p.cargo, p.area, p.telefono].filter(Boolean).map((d) => (
                    <span key={d}>{d}</span>
                  ))}
                </p>
              </li>
            ))}
          </ul>
        </section>
      )}
      {r && r.documentos.length > 0 && (
        <section aria-labelledby="documentos">
          <h2 id="documentos">Documentos</h2>
          <ul className="ramas">
            {r.documentos.map((d) => (
              <li key={d.id}>
                <Link href={`/documentos/${d.id}`}>{d.titulo}</Link>
                <p>
                  <span>{d.vigente ? `Versión ${d.vigente}` : "Todavía no rige"}</span>
                </p>
              </li>
            ))}
          </ul>
        </section>
      )}
      {r && r.comunicados.length > 0 && (
        <section aria-labelledby="comunicados">
          <h2 id="comunicados">Comunicados</h2>
          <ul className="ramas">
            {r.comunicados.map((c) => (
              <li key={c.id}>
                <Link href={`/comunicados/${c.id}`}>{c.titulo}</Link>
                <p>
                  <span>{dia(c.publicado_en)}</span>
                </p>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
