import { Estado } from "@forja/panel/componentes/Estado";
import { Filtro } from "@forja/panel/componentes/Filtro";
import { numeroDePagina, Paginas } from "@forja/panel/componentes/Paginas";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { momento } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { estadoDeSolicitud, resumen, solicitudes } from "@/lib/datos";

export const metadata: Metadata = { title: "Solicitudes" };

const VISTAS = [
  { valor: "abiertas", texto: "Abiertas", href: "/solicitudes" },
  { valor: "resueltas", texto: "Resueltas", href: "/solicitudes?ver=resueltas" },
  { valor: "todas", texto: "Todas", href: "/solicitudes?ver=todas" },
];

export default async function Solicitudes({ searchParams }: PageProps<"/solicitudes">) {
  const busqueda = await searchParams;
  const ver = VISTAS.find((v) => v.valor === busqueda.ver)?.valor ?? "abiertas";
  const pagina = numeroDePagina(busqueda.pagina);
  const [r, { filas, hay_mas }] = await Promise.all([resumen(), solicitudes(ver, pagina)]);
  const equipo = r.vista === "equipo";

  return (
    <>
      <header className="titulo">
        <h1>Solicitudes</h1>
        <Link className="boton" data-enfasis="principal" href="/solicitudes/nueva">
          {equipo ? "Registrar solicitud" : "Pedir ayuda"}
        </Link>
      </header>
      <section aria-label="Lista de solicitudes">
        <Filtro nombre="Qué solicitudes ver" opciones={VISTAS} actual={ver} />
      <Tabla
        titulo={`Solicitudes ${ver}`}
        columnas={["Asunto", "Número", ...(equipo ? ["Cliente"] : []), "Estado", "Último cambio"]}
        filas={filas.map((s) => {
          const estado = estadoDeSolicitud(s.estado, r.vista);
          return {
            id: s.id,
            celdas: [
              <Link key="a" href={`/solicitudes/${s.id}`}>
                {s.asunto}
              </Link>,
              s.numero,
              ...(equipo ? [s.cliente] : []),
              <Estado key="e" tono={estado.tono}>
                {estado.texto}
              </Estado>,
              momento(s.actualizada_en),
            ],
          };
        })}
        vacio={
          <p>
            {ver === "resueltas"
              ? "Todavía no hay solicitudes resueltas."
              : equipo
                ? "No hay solicitudes. Cuando un cliente pida ayuda, aparecerá aquí."
                : "No hay solicitudes. Si algo no funciona o necesita un cambio, pida ayuda y siga aquí la respuesta."}
          </p>
        }
      />
      <Paginas pagina={pagina} hayMas={hay_mas} enlace={(n) => `/solicitudes?ver=${ver}&pagina=${n}`} />
      </section>
    </>
  );
}
