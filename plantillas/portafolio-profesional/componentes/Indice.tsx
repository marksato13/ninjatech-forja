import type { Portafolio } from "@/contenido/esquema";
import { Contacto, DatosDe, Foto, Formacion, Imagen, Oficio, Parrafos, Preguntas, Servicios } from "./Comunes";

/** La portada es la lista de proyectos. Se abre uno a la vez, sin salir de la página. */
export function Indice({ p }: { p: Portafolio }) {
  const proyectos = p.trabajos?.elementos ?? [];
  return (
    <>
      <header>
        <strong>{p.persona.nombre}</strong>
        <Oficio p={p} />
        <a href="#contacto">Contacto</a>
      </header>
      <main id="contenido" tabIndex={-1}>
        <h1>{p.presentacion.titular}</h1>
        {proyectos.length > 0 && (
          <section className="lista" id="trabajos">
            <h2 className="oculto">{p.trabajos?.titulo}</h2>
            {proyectos.map((t, i) => (
              <details key={t.titulo} name="proyectos" open={i === 0}>
                <summary>
                  <h3>{t.titulo}</h3>
                  <span>{t.anio}</span>
                </summary>
                <div className="abierto">
                  <Imagen trabajo={t} primera={i === 0} />
                  <div>
                    <p>{t.resumen}</p>
                    <DatosDe trabajo={t} />
                  </div>
                </div>
              </details>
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
