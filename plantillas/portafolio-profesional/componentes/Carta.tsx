import type { Portafolio } from "@/contenido/esquema";
import { Contacto, Formacion, Foto, Preguntas, Servicios, Vias } from "./Comunes";
import { Trabajos } from "./Trabajos";

/** La página es una carta: se lee de corrido, la firma quien atiende y el contacto queda al lado. */
export function Carta({ p }: { p: Portafolio }) {
  const { persona, presentacion, contacto } = p;
  return (
    <div className="hoja">
      <main id="contenido" tabIndex={-1}>
        <article className="misiva">
          <h1>{presentacion.titular}</h1>
          {presentacion.parrafos.map((t) => (
            <p key={t}>{t}</p>
          ))}
          <p className="firma">
            {persona.nombre}
            <span>
              {persona.profesion}
              {persona.colegiatura && `. ${persona.colegiatura}`}
            </span>
          </p>
        </article>
        <Servicios p={p} />
        <Trabajos p={p} />
        <Preguntas p={p} />
        <Formacion p={p} />
        <Contacto p={p} />
      </main>
      <aside aria-label="Pedir una cita">
        <Foto p={p} />
        <p>
          <strong>{persona.nombre}</strong>
          {persona.especialidad ?? persona.profesion}, {persona.ciudad}
        </p>
        {contacto.atencion && <p>{contacto.atencion}</p>}
        <Vias p={p} />
      </aside>
    </div>
  );
}
