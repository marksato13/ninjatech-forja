import "server-only";
import { cookies } from "next/headers";
import { cache } from "react";
import { z } from "zod";
import { leer, pedir } from "./api.ts";
import { COOKIE, OPCIONES, vidaDelAcceso } from "./cookies.ts";

export const Yo = z.object({
  id: z.string(),
  correo: z.string(),
  nombre: z.string(),
  membresias: z.array(z.object({ organizacion_id: z.string(), razon_social: z.string(), rol: z.string() })),
});

type Tokens = { token_acceso: string; token_refresco: string; expira_en_segundos: number };

/** Deja abierta la sesión en este navegador. `false` si la cuenta no tiene acceso a ninguna empresa. */
export async function guardarSesion(tokens: Tokens): Promise<boolean> {
  const token = tokens.token_acceso;
  const { membresias } = Yo.parse(await (await pedir("/auth/yo", { token })).json());
  const galletas = await cookies();
  const anterior = galletas.get(COOKIE.empresa)?.value;
  const empresa = membresias.find((m) => m.organizacion_id === anterior) ?? membresias[0];
  if (!empresa) {
    await pedir("/auth/salir", { metodo: "POST", token });
    return false;
  }
  galletas.set(COOKIE.acceso, token, { ...OPCIONES, maxAge: vidaDelAcceso(tokens.expira_en_segundos) });
  galletas.set(COOKIE.refresco, tokens.token_refresco, OPCIONES);
  galletas.set(COOKIE.empresa, empresa.organizacion_id, OPCIONES);
  return true;
}

/** Quién mira y desde qué empresa. Una sola consulta por petición. */
export const sesionActual = cache(async () => {
  const yo = await leer("/auth/yo", Yo);
  const elegida = (await cookies()).get(COOKIE.empresa)?.value;
  return { ...yo, empresa: yo.membresias.find((m) => m.organizacion_id === elegida) ?? null };
});
