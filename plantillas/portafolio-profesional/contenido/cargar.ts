import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { EsquemaPortafolio, sinVacios, type Portafolio } from "./esquema.ts";

/** Lee y valida un portafolio. Un dato mal escrito detiene la construcción: la versión publicada sigue en pie. */
export function cargar(archivo: string, raiz: string = process.cwd()): Portafolio {
  const resultado = EsquemaPortafolio.safeParse(sinVacios(JSON.parse(readFileSync(join(raiz, archivo), "utf8"))));
  if (!resultado.success) {
    const detalle = resultado.error.issues.map((p) => `  · ${p.path.join(".") || "(raíz)"}: ${p.message}`).join("\n");
    throw new Error(`${archivo} tiene datos por corregir:\n${detalle}`);
  }
  const datos = resultado.data;
  const imagenes = [datos.persona.foto, ...(datos.trabajos?.elementos ?? []).map((t) => t.imagen)];
  const faltan = imagenes.filter((ruta) => ruta && !existsSync(join(raiz, "public", ruta)));
  if (faltan.length > 0) throw new Error(`${archivo} usa imágenes que no existen en public/: ${faltan.join(", ")}`);
  return datos;
}
