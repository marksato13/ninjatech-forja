import { Estado } from "@forja/panel/componentes/Estado";
import { momento } from "@forja/panel/formato";
import { ESTADO_DE_ENVIO, type Actividad } from "@/lib/datos";

const TIPO: Record<Actividad["tipo"], string> = {
  llamada: "Llamada",
  reunion: "Reunión",
  nota: "Nota",
  correo: "Correo",
  interesado: "Escribió",
  cambio: "Cambio",
};

export function Historia({ actividades }: { actividades: Actividad[] }) {
  if (actividades.length === 0) return <p>Todavía no hay nada anotado.</p>;
  return (
    <ol className="ramas">
      {actividades.map((a) => (
        <li key={a.id}>
          <p>
            <strong>{TIPO[a.tipo]}</strong>
            <span>
              {a.autor ? `${a.autor}, ` : ""}
              <time dateTime={a.ocurrida_en}>{momento(a.ocurrida_en)}</time>
            </span>
            {a.envio && <Estado tono={ESTADO_DE_ENVIO[a.envio].tono}>{ESTADO_DE_ENVIO[a.envio].texto}</Estado>}
          </p>
          <p className="mensaje">{a.asunto ? `${a.asunto}\n${a.texto}` : a.texto}</p>
        </li>
      ))}
    </ol>
  );
}
