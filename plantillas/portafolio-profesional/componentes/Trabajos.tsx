import type { Portafolio } from "@/contenido/esquema";
import { DatosDe, Imagen } from "./Comunes";

/** Lista de trabajos completa. La usan los diseños que no los ponen en primer plano. */
export function Trabajos({ p }: { p: Portafolio }) {
  if (!p.trabajos || p.trabajos.elementos.length === 0) return null;
  return (
    <section className="trabajos" id="trabajos">
      <h2>{p.trabajos.titulo}</h2>
      {p.trabajos.elementos.map((t, i) => (
        <article key={t.titulo} id={`trabajo-${i + 1}`}>
          <Imagen trabajo={t} />
          <div>
            <h3>
              {t.titulo}, {t.anio}
            </h3>
            <p>{t.resumen}</p>
            <DatosDe trabajo={t} />
          </div>
        </article>
      ))}
    </section>
  );
}
