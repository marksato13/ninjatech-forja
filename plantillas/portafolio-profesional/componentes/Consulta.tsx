import type { Portafolio } from "@/contenido/esquema";
import { Contacto, Formacion, Foto, Oficio, Parrafos, Preguntas, Vias } from "./Comunes";
import { Trabajos } from "./Trabajos";

/** Empieza por quien visita: primero reconoce lo que necesita y después conoce a quien atiende. */
export function Consulta({ p }: { p: Portafolio }) {
  return (
    <>
      <header>
        <strong>{p.persona.nombre}</strong>
        <Oficio p={p} />
      </header>
      <main id="contenido" tabIndex={-1}>
        <section className="apertura">
          <h1>{p.presentacion.titular}</h1>
          <div className="motivos">
            <h2>{p.servicios.titulo}</h2>
            {p.servicios.elementos.map((s, i) => (
              <details key={s.titulo} name="motivos" open={i === 0}>
                <summary>{s.titulo}</summary>
                <p>{s.descripcion}</p>
              </details>
            ))}
            <Vias p={p} />
          </div>
        </section>
        <section className="quien">
          <h2>Cómo trabajo</h2>
          <div>
            <Foto p={p} />
            <Parrafos p={p} />
          </div>
        </section>
        <Trabajos p={p} />
        <Preguntas p={p} />
        <Formacion p={p} />
      </main>
      <Contacto p={p} />
    </>
  );
}
