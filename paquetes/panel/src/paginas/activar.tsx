import { connection } from "next/server";
import { Activacion } from "../componentes/Activacion.tsx";
import type { Sitio } from "../sitio.ts";

export async function PaginaActivar({ sitio }: { sitio: Sitio }) {
  // Se dibuja en cada visita: la política de contenido lleva un valor distinto cada vez.
  await connection();
  return (
    <main className="acceso">
      <h1>Cree su clave para {sitio.nombre}</h1>
      <Activacion soporte={sitio.soporte} />
    </main>
  );
}
