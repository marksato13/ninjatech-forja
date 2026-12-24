import { existsSync } from "node:fs";
import { join } from "node:path";
import { anclaDe, EsquemaSitio, type SeccionSitio, type Sitio } from "./esquema";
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

/** El menú también sale en la página 404, donde `#servicios` a secas no lleva a nada. */
export const desdeCualquierPagina = (destino: string): string => (destino.startsWith("#") ? `/${destino}` : destino);

const existeArchivo = (ruta: string): boolean => existsSync(join(process.cwd(), "public", ruta));

type Enlace = { etiqueta: string; destino: string };

function enlacesDe(seccion: SeccionSitio): Enlace[] {
  if (seccion.tipo === "portada" || seccion.tipo === "llamada") return seccion.acciones;
  if (seccion.tipo === "servicios") {
    return seccion.elementos.flatMap(({ titulo, destino }) => (destino ? [{ etiqueta: titulo, destino }] : []));
  }
  return [];
}

/**
 * Comprueba que todo enlace de la página lleve a algún sitio y que las imágenes existan.
 *
 * Un enlace muerto en la portada de un cliente es un defecto de entrega. Esto lo
 * detiene en el build. Las direcciones externas no se visitan: solo se mira que
 * tengan forma de dirección.
 */
export function verificarDestinos(contenido: Sitio = sitio): void {
  const anclas = contenido.portada.map(anclaDe);
  const problemas = anclas
    .filter((ancla, indice) => ancla === "contenido" || anclas.indexOf(ancla) !== indice)
    .map((ancla) => `El ancla «${ancla}» ya está en uso. Da otra a la sección con el campo «ancla»`);

  const enlaces = [...contenido.navegacion, ...contenido.portada.flatMap(enlacesDe), ...contenido.pie.enlaces];
  for (const { etiqueta, destino } of enlaces) {
    const existe =
      destino === "/" ||
      (destino.startsWith("#") && anclas.includes(destino.slice(1))) ||
      (destino.startsWith("/") && existeArchivo(destino)) ||
      /^(https?:\/\/|mailto:|tel:)./.test(destino);
    if (!existe) problemas.push(`«${etiqueta}» apunta a ${destino}, que no existe`);
  }

  for (const imagen of [contenido.marca.logotipo?.ruta, contenido.seo.imagenCompartir]) {
    if (imagen && !existeArchivo(imagen)) problemas.push(`Falta la imagen public${imagen}`);
  }

  if (problemas.length > 0) {
    throw new Error(`Hay enlaces o imágenes que no existen en contenido/sitio.json:\n${problemas.map((p) => `  · ${p}`).join("\n")}`);
  }
}
