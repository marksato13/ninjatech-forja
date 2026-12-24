import type { AccionSitio } from "@/contenido/esquema";

export function Acciones({ acciones }: { acciones: AccionSitio[] }) {
  if (acciones.length === 0) return null;

  return (
    <div className="acciones">
      {acciones.map((accion) => (
        <a key={accion.destino} className="boton" href={accion.destino} data-enfasis={accion.enfasis}>
          {accion.etiqueta}
        </a>
      ))}
    </div>
  );
}
