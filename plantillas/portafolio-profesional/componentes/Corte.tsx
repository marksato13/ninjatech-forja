import type { Portafolio } from "@/contenido/esquema";
import { Contacto, Formacion, Foto, Oficio, Parrafos, Preguntas, Servicios, Vias } from "./Comunes";
import { Trabajos } from "./Trabajos";

/** Las obras se plantan por año sobre el corte de un terreno, como en un perfil longitudinal. */
export function Corte({ p }: { p: Portafolio }) {
  const obras = (p.trabajos?.elementos ?? []).map((o, i) => ({ ...o, i })).sort((a, b) => a.anio - b.anio);
  return (
    <>
      <main id="contenido" tabIndex={-1}>
        <section className="perfil">
          <div className="identidad">
            <h1>{p.persona.nombre}</h1>
            <Oficio p={p} />
            <p className="titular">{p.presentacion.titular}</p>
          </div>
          {obras.length > 0 && (
            <ol>
              {obras.map((o) => (
                <li key={o.titulo}>
                  <a href={`#trabajo-${o.i + 1}`}>
                    <span>{o.anio}</span> {o.titulo}
                  </a>
                </li>
              ))}
            </ol>
          )}
          <svg className="terreno" viewBox="0 0 1200 220" preserveAspectRatio="none" aria-hidden="true">
            <path className="estrato-1" d="M0 26C160 6 300 40 460 30S760 4 900 20s200 16 300 2v198H0z" />
            <path className="estrato-2" d="M0 84c200 26 340-14 560 6s380 34 640-4v134H0z" />
            <path className="estrato-3" d="M0 158c240-22 420 22 640 6s360-26 560-4v60H0z" />
          </svg>
        </section>
        <section className="quien">
          <h2>Cómo trabajo</h2>
          <div>
            <Foto p={p} />
            <Parrafos p={p} />
            <Vias p={p} />
          </div>
        </section>
        <Trabajos p={p} />
        <Servicios p={p} />
        <Preguntas p={p} />
        <Formacion p={p} />
      </main>
      <Contacto p={p} />
    </>
  );
}
