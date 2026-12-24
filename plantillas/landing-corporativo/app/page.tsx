import { Seccion } from "@/componentes/Seccion";
import { sitio } from "@/contenido/cargar";
import { organizacionJsonLd } from "@/contenido/organizacion";

/**
 * Portada.
 *
 * El orden de las secciones lo decide `contenido/sitio.json`, no este archivo.
 * Añadir, quitar o reordenar secciones para un cliente es editar el JSON.
 */
export default function Portada() {
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: organizacionJsonLd(sitio) }} />
      {sitio.portada.map((seccion, indice) => (
        <Seccion key={`${seccion.tipo}-${indice}`} seccion={seccion} esPrimera={indice === 0} />
      ))}
    </>
  );
}
