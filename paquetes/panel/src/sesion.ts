import "server-only";
import { cookies } from "next/headers";
import { cache } from "react";
import { z } from "zod";
import { leer } from "./api.ts";
import { COOKIE } from "./cookies.ts";

export const Yo = z.object({
  id: z.string(),
  correo: z.string(),
  nombre: z.string(),
  membresias: z.array(z.object({ organizacion_id: z.string(), razon_social: z.string(), rol: z.string() })),
});

/** Quién mira y desde qué empresa. Una sola consulta por petición. */
export const sesionActual = cache(async () => {
  const yo = await leer("/auth/yo", Yo);
  const elegida = (await cookies()).get(COOKIE.empresa)?.value;
  return { ...yo, empresa: yo.membresias.find((m) => m.organizacion_id === elegida) ?? null };
});
