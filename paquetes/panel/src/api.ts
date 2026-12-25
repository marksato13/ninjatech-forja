import "server-only";
import { cookies, headers } from "next/headers";
import { notFound, redirect } from "next/navigation";
import type { z } from "zod";
import { COOKIE } from "./cookies.ts";
import { urlDeLaApi } from "./entorno.ts";

/** Lo que la API rechazó, con un mensaje que se puede mostrar a la persona. */
export class ErrorDeApi extends Error {
  readonly estado: number;
  readonly pideIdentidad: boolean;
  constructor(estado: number, mensaje: string, pideIdentidad = false) {
    super(mensaje);
    this.estado = estado;
    this.pideIdentidad = pideIdentidad;
  }
}

type Opciones = { metodo?: "GET" | "POST" | "PUT" | "PATCH"; cuerpo?: object | FormData; token?: string };

/** El último salto lo escribe el proxy inverso de confianza; los anteriores los puede inventar el cliente. */
async function pasarIp(envio: Headers): Promise<void> {
  const ip = (await headers()).get("x-forwarded-for")?.split(",").at(-1)?.trim();
  if (ip) envio.set("X-Forwarded-For", ip);
}

/** Llama a la API sin sesión, para entrar. `null` si no responde. */
export async function pedirSinSesion(ruta: string, cuerpo: object): Promise<Response | null> {
  const envio = new Headers({ "Content-Type": "application/json" });
  await pasarIp(envio);
  return fetch(urlDeLaApi(ruta), {
    method: "POST",
    headers: envio,
    body: JSON.stringify(cuerpo),
    cache: "no-store",
    signal: AbortSignal.timeout(15_000),
  }).catch(() => null);
}

/** Llama a la API con la sesión y la empresa de quien mira. Devuelve la respuesta sin leer. */
export async function pedir(ruta: string, { metodo = "GET", cuerpo, token }: Opciones = {}): Promise<Response> {
  const galletas = await cookies();
  const acceso = token ?? galletas.get(COOKIE.acceso)?.value;
  if (!acceso) redirect("/entrar");
  const envio = new Headers({ Authorization: `Bearer ${acceso}` });
  const empresa = galletas.get(COOKIE.empresa)?.value;
  if (empresa) envio.set("X-Organizacion", empresa);
  await pasarIp(envio);
  const formulario = cuerpo instanceof FormData;
  if (cuerpo && !formulario) envio.set("Content-Type", "application/json");

  const r = await fetch(urlDeLaApi(ruta), {
    method: metodo,
    headers: envio,
    body: formulario ? cuerpo : cuerpo && JSON.stringify(cuerpo),
    cache: "no-store",
    signal: AbortSignal.timeout(30_000),
  });
  if (r.ok) return r;
  if (r.status === 401 && token === undefined && ruta !== "/auth/reautenticar") redirect("/entrar");
  throw await leerError(r);
}

export async function leerError(r: Response): Promise<ErrorDeApi> {
  const detalle: unknown = await r.json().then((c) => c.detail, () => null);
  // Los errores de validación llegan como lista técnica: no se muestran tal cual.
  const mensaje =
    typeof detalle === "string" && r.status < 500
      ? detalle
      : r.status === 422
        ? "Hay datos que no son válidos. Revíselos."
        : "El servicio no pudo completar la operación. Vuelva a intentarlo.";
  return new ErrorDeApi(r.status, mensaje, r.headers.get("x-reautenticacion") === "requerida");
}

const NO_ESTA = [403, 404, 422];

/** Lee datos para una página. Lo que no existe, no es suyo o es una dirección mal escrita muestra la 404. */
export async function leer<E extends z.ZodType>(ruta: string, esquema: E): Promise<z.output<E>> {
  try {
    return esquema.parse(await (await pedir(ruta)).json());
  } catch (error) {
    if (error instanceof ErrorDeApi && NO_ESTA.includes(error.estado)) notFound();
    throw error;
  }
}
