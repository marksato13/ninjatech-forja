import { sesionActual } from "@forja/panel/sesion";
import type { Metadata } from "next";
import Link from "next/link";
import { FichaDeVenta } from "@/componentes/FichaDeVenta";
import { oportunidad, resumen, tareas } from "@/lib/datos";

type Props = PageProps<"/oportunidades/[id]">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await oportunidad((await params).id)).titulo };
}

export default async function PaginaDeOportunidad({ params }: Props) {
  const { id } = await params;
  const [yo, r, f, pendientes] = await Promise.all([sesionActual(), resumen(), oportunidad(id), tareas({ ver: "todas", oportunidad_id: id })]);
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/oportunidades">Oportunidades</Link>
          <h1>{f.titulo}</h1>
        </div>
      </header>
      <div className="ficha-entera">
        <FichaDeVenta r={r} f={f} tareas={pendientes.filas} yo={yo.id} titulos="h2" />
      </div>
    </>
  );
}
