import "server-only";
import { z } from "zod";
import { ErrorDeApi, pedir } from "./api.ts";
import type { EstadoDeFormulario } from "./estado.ts";

const CampoCodigo = z.string().regex(/^[0-9]{6}$/, "Son los 6 números de su aplicación");

/**
 * Valida un formulario, ejecuta la operación y traduce lo que falle a mensajes.
 * Si llegan la clave y el código, confirma antes la identidad.
 */
export async function atender<E extends z.ZodType>(
  datos: FormData,
  esquema: E,
  operar: (valores: z.output<E>) => Promise<EstadoDeFormulario>,
): Promise<EstadoDeFormulario> {
  const pideIdentidad = datos.has("confirmar_clave");
  const leido = esquema.safeParse(Object.fromEntries([...datos].filter(([nombre]) => !nombre.startsWith("$"))));
  if (!leido.success) {
    const campos: Record<string, string> = {};
    for (const p of leido.error.issues) campos[String(p.path[0] ?? "")] ??= p.message;
    return { error: "Revise los datos señalados.", campos, pideIdentidad };
  }
  try {
    if (pideIdentidad) {
      const codigo = CampoCodigo.safeParse(datos.get("confirmar_codigo"));
      if (!codigo.success) {
        return {
          error: "Revise los datos señalados.",
          campos: { confirmar_codigo: "Son los 6 números de su aplicación" },
          pideIdentidad,
        };
      }
      await pedir("/auth/reautenticar", {
        metodo: "POST",
        cuerpo: { clave: String(datos.get("confirmar_clave")), codigo: codigo.data },
      });
    }
    return await operar(leido.data);
  } catch (error) {
    // Lo demás, incluida una redirección, sigue su curso.
    if (!(error instanceof ErrorDeApi)) throw error;
    if (error.pideIdentidad) return { pideIdentidad: true };
    return { error: error.message, pideIdentidad };
  }
}

/** Texto obligatorio con su mensaje. */
export const texto = (minimo: number, maximo: number, mensaje: string) =>
  z.string().trim().min(minimo, mensaje).max(maximo, `No puede pasar de ${maximo} caracteres`);
