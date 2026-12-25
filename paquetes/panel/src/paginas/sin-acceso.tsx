import { salir } from "../acciones/acceso.ts";
import { ElegirEmpresa } from "../componentes/ElegirEmpresa.tsx";
import { sesionActual } from "../sesion.ts";

/** La sesión es buena, pero le retiraron el acceso a la empresa con la que trabajaba. */
export async function PaginaSinAcceso({ soporte }: { soporte: string }) {
  const { membresias } = await sesionActual();
  return (
    <main className="acceso">
      <h1>Ya no tiene acceso a esta empresa</h1>
      <p>
        Si cree que es un error, escriba a <a href={`mailto:${soporte}`}>{soporte}</a>.
      </p>
      {membresias.length > 0 && <ElegirEmpresa membresias={membresias} />}
      <form action={salir}>
        <button className="boton">Salir</button>
      </form>
    </main>
  );
}
