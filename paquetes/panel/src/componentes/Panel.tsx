import { salir } from "../acciones/acceso.ts";
import { Navegacion, type Enlace } from "./Navegacion.tsx";

type Props = { empresa: string; detalle?: string | null; persona: string; enlaces: Enlace[]; children: React.ReactNode };

/** Estructura de todo sistema con sesión: menú a un lado y contenido al otro. */
export function Panel({ empresa, detalle, persona, enlaces, children }: Props) {
  return (
    <div className="panel">
      <a className="saltar" href="#contenido">
        Saltar al contenido
      </a>
      <header className="panel-lado">
        <p className="panel-empresa">
          <strong>{empresa}</strong>
          {detalle && <span>{detalle}</span>}
        </p>
        <Navegacion enlaces={enlaces}>
          <form action={salir} className="panel-persona">
            <span>{persona}</span>
            <button className="enlace">Salir</button>
          </form>
        </Navegacion>
      </header>
      <main id="contenido" tabIndex={-1}>
        {children}
      </main>
    </div>
  );
}
