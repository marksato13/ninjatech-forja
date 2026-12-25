import { Buscador } from "@forja/panel/componentes/Buscador";
import { Estado } from "@forja/panel/componentes/Estado";
import { numeroDePagina, Paginas } from "@forja/panel/componentes/Paginas";
import { Tabla } from "@forja/panel/componentes/Tabla";
import type { Metadata } from "next";
import Link from "next/link";
import { Telefono } from "@/componentes/Telefono";
import { contactos } from "@/lib/datos";

export const metadata: Metadata = { title: "Contactos" };

export default async function Contactos({ searchParams }: PageProps<"/contactos">) {
  const busqueda = await searchParams;
  const q = typeof busqueda.q === "string" ? busqueda.q.trim().slice(0, 100) : "";
  const pagina = numeroDePagina(busqueda.pagina);
  const { filas, hay_mas } = await contactos(q, pagina);
  return (
    <>
      <header className="titulo">
        <h1>Contactos</h1>
        <Buscador key={q} ruta="/contactos" etiqueta="Buscar por nombre, empresa, correo o teléfono" valor={q} />
        <Link className="boton" data-enfasis="principal" href="/contactos/nuevo">
          Registrar contacto
        </Link>
      </header>
      <section aria-label="Lista de contactos">
        {q && (
          <p>
            Resultados de «{q}». <Link href="/contactos">Ver todos</Link>
          </p>
        )}
        <Tabla
          titulo={q ? `Contactos que coinciden con ${q}` : "Contactos"}
          columnas={["Contacto", "Empresa", "Correo", "Teléfono", "Ventas abiertas"]}
          cifras={[4]}
          filas={filas.map((c) => ({
            id: c.id,
            celdas: [
              <Link key="n" href={`/contactos/${c.id}`}>
                {c.nombre}
              </Link>,
              c.empresa,
              c.correo && (
                <span key="c" className="junto">
                  {c.correo} {c.no_escribir && <Estado tono="riesgo">No quiere correos</Estado>}
                </span>
              ),
              c.telefono && <Telefono key="t" numero={c.telefono} />,
              c.abiertas,
            ],
          }))}
          vacio={<p>{q ? "Ningún contacto coincide. Pruebe con menos palabras." : "Todavía no hay contactos."}</p>}
        />
        <Paginas pagina={pagina} hayMas={hay_mas} enlace={(n) => `/contactos?${new URLSearchParams({ q, pagina: String(n) })}`} />
      </section>
    </>
  );
}
