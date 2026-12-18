import { EsquemaSitio, type Sitio } from "./esquema";
import datos from "./sitio.json";

/**
 * Carga y valida el contenido del sitio.
 *
 * Se ejecuta en tiempo de construcción. Si `sitio.json` no cumple el esquema,
 * el build falla con la ruta exacta del campo que está mal. Es deliberado: un
 * contenido incompleto debe detenerse aquí y no llegar a producción.
 */
function cargar(): Sitio {
  const resultado = EsquemaSitio.safeParse(datos);

  if (!resultado.success) {
    const detalle = resultado.error.issues
      .map((problema) => `  · ${problema.path.join(".") || "(raíz)"}: ${problema.message}`)
      .join("\n");

    throw new Error(
      `El contenido de contenido/sitio.json no cumple el esquema:\n${detalle}\n\n` +
        `Revisa contenido/esquema.ts para ver qué espera cada campo.`,
    );
  }

  return resultado.data;
}

export const sitio = cargar();

/**
 * Comprueba que todo destino interno apunte a algo que existe.
 *
 * Un enlace de navegación hacia una sección ausente es un enlace muerto, y un
 * enlace muerto en la portada de un cliente es un defecto de entrega. Esto lo
 * detiene en el build.
 */
export function verificarDestinos(contenido: Sitio = sitio): void {
  const anclasDisponibles = new Set<string>();
  for (const seccion of contenido.portada) {
    anclasDisponibles.add(`#${seccion.tipo}`);
  }

  const rutasDisponibles = new Set<string>(["/"]);
  for (const pagina of contenido.paginas) {
    rutasDisponibles.add(pagina.ruta);
  }

  const rotos: string[] = [];

  for (const elemento of [...contenido.navegacion, ...contenido.pie.enlaces]) {
    const destino = elemento.destino;

    const esExterno = /^(https?:|mailto:|tel:)/.test(destino);
    if (esExterno) continue;

    if (destino.startsWith("#")) {
      if (!anclasDisponibles.has(destino)) {
        rotos.push(`«${elemento.etiqueta}» apunta a ${destino}, que no existe en la portada`);
      }
      continue;
    }

    if (!rutasDisponibles.has(destino)) {
      rotos.push(`«${elemento.etiqueta}» apunta a ${destino}, que no está declarada en paginas`);
    }
  }

  if (rotos.length > 0) {
    throw new Error(`Hay enlaces de navegación sin destino:\n${rotos.map((r) => `  · ${r}`).join("\n")}`);
  }
}
