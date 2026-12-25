import { Estado } from "@forja/panel/componentes/Estado";
import { Filtro } from "@forja/panel/componentes/Filtro";
import { numeroDePagina, Paginas } from "@forja/panel/componentes/Paginas";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { dia, diaCivil } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { estadoDeTramite, tramites } from "@/lib/datos";

export const metadata: Metadata = { title: "Trámites" };

const VISTAS = [
  { valor: "mios", texto: "Los que pedí", href: "/tramites", vacio: "Todavía no ha pedido ningún trámite." },
  { valor: "por_decidir", texto: "Por decidir", href: "/tramites?ver=por_decidir", vacio: "Ningún trámite espera su decisión." },
  { valor: "todos", texto: "Todos los que puedo ver", href: "/tramites?ver=todos", vacio: "Todavía no hay trámites." },
] as const;

export default async function Tramites({ searchParams }: PageProps<"/tramites">) {
  const busqueda = await searchParams;
  const vista = VISTAS.find((v) => v.valor === busqueda.ver) ?? VISTAS[0];
  const pagina = numeroDePagina(busqueda.pagina);
  const { filas, hay_mas } = await tramites(vista.valor, pagina);
  const conPersona = vista.valor !== "mios";
  return (
    <>
      <header className="titulo">
        <h1>Trámites</h1>
        <Link className="boton" data-enfasis="principal" href="/tramites/nuevo">
          Pedir un trámite
        </Link>
      </header>
      <section aria-label="Lista de trámites">
        <Filtro nombre="Qué trámites ver" opciones={[...VISTAS]} actual={vista.valor} />
        <Tabla
          titulo={`Trámites: ${vista.texto.toLowerCase()}`}
          columnas={["Asunto", "Tipo", ...(conPersona ? ["Pide"] : []), "Estado", "Paso en curso", "Pedido"]}
          filas={filas.map((t) => {
            const estado = estadoDeTramite(t);
            return {
              id: t.id,
              celdas: [
                <Link key="a" href={`/tramites/${t.id}`}>
                  {t.asunto}
                </Link>,
                t.nombre_flujo,
                ...(conPersona ? [t.solicitante] : []),
                <Estado key="e" tono={estado.tono}>
                  {estado.texto}
                </Estado>,
                t.paso && t.vence_el ? `${t.paso}, para el ${diaCivil(t.vence_el)}` : null,
                dia(t.creado_en),
              ],
            };
          })}
          vacio={<p>{vista.vacio}</p>}
        />
        <Paginas pagina={pagina} hayMas={hay_mas} enlace={(n) => `/tramites?ver=${vista.valor}&pagina=${n}`} />
      </section>
    </>
  );
}
