import type { Portafolio } from "@/contenido/esquema";
import { Contacto, DatosDe, Foto, Formacion, Imagen, Oficio, Parrafos, Preguntas, Servicios } from "./Comunes";

/** Cada proyecto es una lámina: el dibujo manda y los datos van en el cajetín. */
export function Lamina({ p }: { p: Portafolio }) {
  const proyectos = p.trabajos?.elementos ?? [];
  return (
    <>
      <main id="contenido" tabIndex={-1}>
        <section className="portada">
          <h1>{p.presentacion.titular}</h1>
          <div>
            <strong>{p.persona.nombre}</strong>
            <Oficio p={p} />
            <a href="#contacto">Contacto</a>
          </div>
        </section>
        {proyectos.length > 0 && (
          <section className="laminas" id="trabajos">
            <h2 className="oculto">{p.trabajos?.titulo}</h2>
            {proyectos.map((t, i) => (
              <article key={t.titulo}>
                <Imagen trabajo={t} primera={i === 0} />
                <div className="cajetin">
                  <h3>{t.titulo}</h3>
                  <p>{t.resumen}</p>
                  <DatosDe trabajo={{ ...t, datos: [{ nombre: "Año", valor: String(t.anio) }, ...t.datos] }} />
                </div>
              </article>
            ))}
          </section>
        )}
        <section className="quien">
          <h2>Cómo trabajo</h2>
          <div>
            <Foto p={p} />
            <Parrafos p={p} />
          </div>
        </section>
        <Servicios p={p} />
        <Preguntas p={p} />
        <Formacion p={p} />
      </main>
      <Contacto p={p} />
    </>
  );
}
