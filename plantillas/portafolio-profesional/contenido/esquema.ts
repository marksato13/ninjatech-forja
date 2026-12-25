import { z } from "zod";
import { contraste, DISENOS, FONDOS } from "./disenos.ts";

/**
 * Contenido de un portafolio. Lo edita la propia persona desde Pages CMS, con los
 * campos de `.pages.yml`. Si cambias un campo aquí, cámbialo también allí.
 *
 * No hay campo para testimonios: en salud exponen a pacientes, y en el resto no se
 * pueden comprobar. Los trabajos con su función y su estado dicen más.
 */
const texto = z.string().trim().min(1);

const Trabajo = z.strictObject({
  titulo: texto,
  anio: z.number().int().min(1950).max(2100),
  lugar: texto.optional(),
  /** Qué hizo la persona. Un trabajo de equipo no se presenta como propio. */
  funcion: texto,
  /** Un render o un proyecto en papel no es una obra terminada. */
  estado: z.enum(["Terminado", "En curso", "Proyecto sin construir", "Trabajo académico"]),
  resumen: texto,
  datos: z.array(z.strictObject({ nombre: texto, valor: texto })).max(4).default([]),
  /** Archivo de `public/`. Se muestra en proporción 3:2. */
  imagen: z.string().startsWith("/").optional(),
  /** Qué se ve en la imagen, para quien no la ve. */
  descripcionImagen: texto.optional(),
}).refine((t) => !t.imagen || t.descripcionImagen, {
  path: ["descripcionImagen"],
  error: "Escribe qué se ve en la imagen",
});

export const EsquemaPortafolio = z
  .strictObject({
    /** Muestra el aviso de datos ficticios y pide a los buscadores que no lo indexen. */
    ejemplo: z.boolean().default(false),
    diseno: z.enum(DISENOS),
    acento: z.string().regex(/^#[0-9a-f]{6}$/i, "Usa el formato #rrggbb").optional(),
    persona: z.strictObject({
      nombre: texto,
      profesion: texto,
      especialidad: texto.optional(),
      ciudad: texto,
      /** Colegio profesional y número, para que cualquiera lo compruebe. */
      colegiatura: texto.optional(),
      foto: z.string().startsWith("/").optional(),
    }),
    presentacion: z.strictObject({ titular: texto.max(110), parrafos: z.array(texto).min(1).max(5) }),
    servicios: z.strictObject({
      titulo: texto,
      elementos: z.array(z.strictObject({ titulo: texto, descripcion: texto })).min(1).max(8),
    }),
    trabajos: z.strictObject({ titulo: texto, elementos: z.array(Trabajo).max(12) }).optional(),
    formacion: z.array(z.strictObject({ titulo: texto, institucion: texto, anio: z.number().int() })).default([]),
    preguntas: z.array(z.strictObject({ pregunta: texto, respuesta: texto })).max(8).default([]),
    contacto: z.strictObject({
      invitacion: texto,
      correo: z.string().email(),
      /** Con código de país: sin él, el enlace no abre. */
      whatsapp: z.string().regex(/^\+[\d ]{8,18}$/, "Escribe el código de país, como +51 …").optional(),
      atencion: texto.optional(),
    }),
    redes: z.array(z.strictObject({ nombre: texto, url: z.string().url() })).default([]),
    seo: z.strictObject({ descripcion: texto.max(160), url: z.string().url() }),
  })
  .superRefine(({ acento, diseno }, contexto) => {
    if (!acento) return;
    const razon = contraste(acento, FONDOS[diseno]);
    if (razon >= 4.5) return;
    const medida = (Math.floor(razon * 100) / 100).toFixed(2);
    contexto.addIssue({ code: "custom", path: ["acento"], message: `Contraste de ${medida}:1; necesita 4.5:1. Elige un tono más oscuro` });
  });

export type Portafolio = z.infer<typeof EsquemaPortafolio>;
export type Trabajo = z.infer<typeof Trabajo>;

/** El editor guarda como vacío o nulo lo que la persona no rellena. Aquí equivale a no ponerlo. */
export function sinVacios(valor: unknown): unknown {
  if (Array.isArray(valor)) return valor.map(sinVacios).filter((v) => v !== undefined);
  if (valor === null || valor === "") return undefined;
  if (typeof valor !== "object") return valor;
  const pares = Object.entries(valor).flatMap(([clave, v]) => {
    const limpio = sinVacios(v);
    return limpio === undefined ? [] : [[clave, limpio] as const];
  });
  return pares.length > 0 ? Object.fromEntries(pares) : undefined;
}
