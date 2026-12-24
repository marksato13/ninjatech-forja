import type { Portafolio } from "@/contenido/esquema";
import { Contacto, Formacion, Foto, Oficio, Parrafos, Preguntas, Servicios, Vias } from "./Comunes";
import { Trabajos } from "./Trabajos";

/** Para quien contrata comparando: la tabla de obras aparece antes que cualquier descripción. */
export function Ficha({ p }: { p: Portafolio }) {
  const obras = p.trabajos?.elementos ?? [];
  return (
    <>
      <header className="letrero">
        <div>
          <strong>{p.persona.nombre}</strong>
          <Oficio p={p} />
        </div>
        <Vias p={p} />
      </header>
      <main id="contenido" tabIndex={-1}>
        <section className="resumen">
          <div>
            <h1>{p.presentacion.titular}</h1>
            <Foto p={p} />
            <Parrafos p={p} />
          </div>
          {obras.length > 0 && (
            <table>
              <caption>{p.trabajos?.titulo}</caption>
              <thead>
                <tr>
                  <th scope="col">Obra</th>
                  <th scope="col">Función</th>
                  <th scope="col">Estado</th>
                  <th scope="col">Año</th>
                </tr>
              </thead>
              <tbody>
                {obras.map((o, i) => (
                  <tr key={o.titulo}>
                    <th scope="row">
                      <a href={`#trabajo-${i + 1}`}>{o.titulo}</a>
                    </th>
                    <td>{o.funcion}</td>
                    <td>{o.estado}</td>
                    <td>{o.anio}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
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
