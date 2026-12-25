import { HEXADECIMAL, problemasDeMarca } from "@forja/tokens/marca";
import { z } from "zod";

const Color = z.string().regex(HEXADECIMAL, "Usa el formato #rrggbb").optional();

/** Lo que cambia de un cliente a otro. Un dato mal escrito detiene la construcción. */
const Sitio = z.strictObject({
  nombre: z.string().min(1),
  /** A quién escribir si alguien no puede entrar. */
  soporte: z.email(),
  colores: z
    .strictObject({ acento: Color, tinta: Color })
    .default({})
    .superRefine((colores, contexto) => {
      for (const mensaje of problemasDeMarca(colores)) contexto.addIssue({ code: "custom", message: mensaje });
    }),
});

export type Sitio = z.output<typeof Sitio>;
export const leerSitio = (datos: unknown): Sitio => Sitio.parse(datos);
