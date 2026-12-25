import { Estado } from "@forja/panel/componentes/Estado";
import { Filtro } from "@forja/panel/componentes/Filtro";
import { Tabla } from "@forja/panel/componentes/Tabla";
import type { Metadata } from "next";
import Link from "next/link";
import { personas, resumen } from "@/lib/datos";

export const metadata: Metadata = { title: "Personas" };

export default async function Personas({ searchParams }: PageProps<"/personas">) {
  const [r, busqueda] = await Promise.all([resumen(), searchParams]);
  const area = r.areas.find((a) => a === busqueda.area) ?? "";
  const todas = await personas(area);
  const opciones = [
    { valor: "", texto: "Todas las áreas", href: "/personas" },
    ...r.areas.map((a) => ({ valor: a, texto: a, href: `/personas?${new URLSearchParams({ area: a })}` })),
  ];
  return (
    <>
      <header className="titulo">
        <h1>Personas</h1>
        {r.puede("persona:gestionar") && <p>Cada persona aparece aquí la primera vez que entra con su cuenta de la empresa.</p>}
      </header>
      <section aria-label="Lista de personas">
        {r.areas.length > 0 && <Filtro nombre="Área" opciones={opciones} actual={area} />}
        <Tabla
          titulo={area ? `Personas de ${area}` : "Personas"}
          columnas={["Persona", "Cargo", "Área", "Teléfono", "Correo"]}
          filas={todas.map((p) => ({
            id: p.id,
            celdas: [
              <span key="n">
                <Link href={`/personas/${p.id}`}>{p.nombre}</Link>
                {!p.con_acceso && (
                  <>
                    {" "}
                    <Estado tono="neutro">Sin acceso</Estado>
                  </>
                )}
              </span>,
              p.cargo,
              p.area,
              p.telefono,
              <a key="c" href={`mailto:${p.correo}`}>
                {p.correo}
              </a>,
            ],
          }))}
          vacio={<p>No hay nadie en esta área.</p>}
        />
      </section>
    </>
  );
}
