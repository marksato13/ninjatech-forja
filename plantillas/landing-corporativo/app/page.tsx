import { Seccion } from "@/componentes/Seccion";
import { sitio } from "@/contenido/cargar";

/**
 * Portada.
 *
 * El orden de las secciones lo decide `contenido/sitio.json`, no este archivo.
 * Añadir, quitar o reordenar secciones para un cliente es editar el JSON.
 */
export default function Portada() {
  return sitio.portada.map((seccion, indice) => (
    <Seccion key={`${seccion.tipo}-${indice}`} seccion={seccion} esPrimera={indice === 0} />
  ));
}
