import { Filtro } from "@forja/panel/componentes/Filtro";
import { sesionActual } from "@forja/panel/sesion";
import type { Metadata } from "next";
import Link from "next/link";
import { FichaDeVenta } from "@/componentes/FichaDeVenta";
import { FichaLateral } from "@/componentes/FichaLateral";
import { Tablero } from "@/componentes/Tablero";
import { oportunidad, resumen, tablero, tareas } from "@/lib/datos";
import { elegida, VISTAS } from "@/lib/vistas";

export const metadata: Metadata = { title: "Embudo" };

export default async function Embudo({ searchParams }: PageProps<"/embudo">) {
  const busqueda = await searchParams;
  const ver = elegida(busqueda.ver, VISTAS, "mias");
  const abierta = typeof busqueda.abierta === "string" ? busqueda.abierta : undefined;
  const [yo, r, columnas, f, pendientes] = await Promise.all([
    sesionActual(),
    resumen(),
    tablero(ver),
    abierta ? oportunidad(abierta) : null,
    abierta ? tareas({ ver: "todas", oportunidad_id: abierta }) : null,
  ]);
  const enlace = `/embudo?ver=${ver}`;
  return (
    <>
      <header className="titulo">
        <h1>Embudo</h1>
        <Filtro nombre="Qué oportunidades" opciones={VISTAS.map((v) => ({ ...v, href: `/embudo?ver=${v.valor}` }))} actual={ver} />
        <Link className="boton" data-enfasis="principal" href="/contactos/nuevo">
          Registrar contacto
        </Link>
      </header>
      <div className="con-ficha" data-abierta={f ? true : undefined}>
        <Tablero columnas={columnas} etapas={r.etapas} abierta={f?.id} enlace={enlace} />
        {f && pendientes && (
          <FichaLateral id={f.id} titulo={f.titulo} cerrar={enlace}>
            <FichaDeVenta r={r} f={f} tareas={pendientes.filas} yo={yo.id} ultimas={5} />
          </FichaLateral>
        )}
      </div>
    </>
  );
}
