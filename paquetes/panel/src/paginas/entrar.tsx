import { Entrada } from "../componentes/Entrada.tsx";
import { destinoSeguro } from "../destino.ts";
import { ENTRADA_UNICA } from "../entorno.ts";
import type { Sitio } from "../sitio.ts";

type Busqueda = Promise<Record<string, string | string[] | undefined>>;

const FALLO: Record<string, string> = {
  "sin-acceso": "Esa cuenta no tiene acceso. Pruebe con la cuenta que le dio la empresa.",
  "sin-servicio": "El servicio no responde. Vuelva a intentarlo en unos minutos.",
  vencida: "La entrada tardó demasiado. Empiece de nuevo.",
  cancelada: "No se completó la entrada. Empiece de nuevo.",
};

export async function PaginaEntrar({ sitio, searchParams }: { sitio: Sitio; searchParams: Busqueda }) {
  const { volver, cuenta, fallo } = await searchParams;
  return (
    <main className="acceso">
      <h1>{sitio.nombre}</h1>
      {cuenta === "activada" && <p role="status">Su clave quedó guardada. Entre con ella.</p>}
      {typeof fallo === "string" && FALLO[fallo] && (
        <p className="error" role="alert">
          {FALLO[fallo]}
        </p>
      )}
      {ENTRADA_UNICA ? (
        // Enlace normal: Link lo abriría por adelantado y gastaría un intento.
        <a className="boton" data-enfasis="principal" href={`/entrar/iniciar?${new URLSearchParams({ volver: destinoSeguro(volver) })}`}>
          Entrar con su cuenta de la empresa
        </a>
      ) : (
        <Entrada volver={destinoSeguro(volver)} />
      )}
      <p className="nota">
        ¿No puede entrar? Escriba a <a href={`mailto:${sitio.soporte}`}>{sitio.soporte}</a>.
      </p>
    </main>
  );
}
