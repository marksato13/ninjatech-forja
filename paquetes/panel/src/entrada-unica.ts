import "server-only";
import { cookies } from "next/headers";
import type { NextRequest } from "next/server";
import { z } from "zod";
import { ErrorDeApi, pedir, pedirSinSesion } from "./api.ts";
import { COOKIE, OPCIONES } from "./cookies.ts";
import { destinoSeguro } from "./destino.ts";
import { guardarSesion } from "./sesion.ts";

/**
 * Entrada con la cuenta de la empresa. La API habla con el directorio; aquí solo se guarda
 * el intento en una cookie, que ata la respuesta a este navegador.
 */
const MINUTOS_PARA_VOLVER = 10;
const Intento = z.object({ intento: z.string(), volver: z.string() });

// Relativa: detrás del proxy inverso, la dirección que ve la web no es la pública.
const ir = (a: string) => new Response(null, { status: 303, headers: { Location: a, "Cache-Control": "no-store" } });
const fallo = (motivo: string) => ir(`/entrar?fallo=${motivo}`);

/** GET /entrar/iniciar */
export async function iniciar(peticion: NextRequest): Promise<Response> {
  const busqueda = peticion.nextUrl.searchParams;
  const r = await pedirSinSesion("/sso/iniciar", { confirmar: busqueda.has("confirmar") });
  if (!r?.ok) return fallo("sin-servicio");
  const { url, intento } = await r.json();
  const guardado = JSON.stringify({ intento, volver: destinoSeguro(busqueda.get("volver")) });
  (await cookies()).set(COOKIE.paso, guardado, { ...OPCIONES, maxAge: MINUTOS_PARA_VOLVER * 60 });
  return ir(url);
}

/** GET /entrar/volver, la dirección registrada en el directorio */
export async function volver(peticion: NextRequest): Promise<Response> {
  const galletas = await cookies();
  const guardado = leerIntento(galletas.get(COOKIE.paso)?.value);
  galletas.delete({ name: COOKIE.paso, ...OPCIONES });
  if (!guardado) return fallo("vencida");
  const { code, state } = Object.fromEntries(peticion.nextUrl.searchParams);
  // Sin código: la persona canceló o el directorio no la dejó pasar.
  if (!code || !state) return fallo("cancelada");
  const r = await pedirSinSesion("/sso/completar", { intento: guardado.intento, code, state });
  if (!r || r.status >= 500) return fallo("sin-servicio");
  if (!r.ok) return fallo(r.status === 403 ? "sin-acceso" : "vencida");
  const anterior = galletas.get(COOKIE.acceso)?.value;
  if (!(await guardarSesion(await r.json()))) return fallo("sin-acceso");
  if (anterior) {
    // Volvió a identificarse: la sesión nueva reemplaza a la que tenía aquí.
    await pedir("/auth/salir", { metodo: "POST", token: anterior }).catch((error) => {
      if (!(error instanceof ErrorDeApi)) throw error;
    });
  }
  return ir(guardado.volver);
}

function leerIntento(valor: string | undefined): z.output<typeof Intento> | null {
  try {
    return Intento.parse(JSON.parse(valor ?? ""));
  } catch {
    return null;
  }
}
