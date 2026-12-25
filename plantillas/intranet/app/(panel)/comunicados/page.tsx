import { Estado } from "@forja/panel/componentes/Estado";
import { numeroDePagina, Paginas } from "@forja/panel/componentes/Paginas";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { dia } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { comunicados, resumen } from "@/lib/datos";

export const metadata: Metadata = { title: "Comunicados" };

export default async function Comunicados({ searchParams }: PageProps<"/comunicados">) {
  const pagina = numeroDePagina((await searchParams).pagina);
  const [r, { filas, hay_mas }] = await Promise.all([resumen(), comunicados(pagina)]);
  const publica = r.puede("comunicado:publicar");
  return (
    <>
      <header className="titulo">
        <h1>Comunicados</h1>
        {publica && (
          <Link className="boton" data-enfasis="principal" href="/comunicados/nuevo">
            Escribir un comunicado
          </Link>
        )}
      </header>
      <Tabla
        titulo="Comunicados"
        columnas={["Título", "Para", "Publicó", "Fecha", "Le toca"]}
        filas={filas.map((c) => ({
          id: c.id,
          celdas: [
            <Link key="t" href={`/comunicados/${c.id}`}>
              {c.titulo}
            </Link>,
            c.area ?? "Toda la empresa",
            c.autor,
            dia(c.publicado_en),
            c.por_confirmar && (
              <Estado key="e" tono="aviso">
                Confirmar
              </Estado>
            ),
          ],
        }))}
        vacio={<p>{publica ? "Todavía no hay comunicados. Escriba el primero." : "Todavía no hay comunicados."}</p>}
      />
      <Paginas pagina={pagina} hayMas={hay_mas} enlace={(n) => `/comunicados?pagina=${n}`} />
    </>
  );
}
