import { Entrada } from "../componentes/Entrada.tsx";
import { destinoSeguro } from "../destino.ts";
import type { Sitio } from "../sitio.ts";

type Busqueda = Promise<Record<string, string | string[] | undefined>>;

export async function PaginaEntrar({ sitio, searchParams }: { sitio: Sitio; searchParams: Busqueda }) {
  const { volver, cuenta } = await searchParams;
  return (
    <main className="acceso">
      <h1>{sitio.nombre}</h1>
      {cuenta === "activada" && <p role="status">Su clave quedó guardada. Entre con ella.</p>}
      <Entrada volver={destinoSeguro(volver)} />
      <p className="nota">
        ¿No puede entrar? Escriba a <a href={`mailto:${sitio.soporte}`}>{sitio.soporte}</a>.
      </p>
    </main>
  );
}
