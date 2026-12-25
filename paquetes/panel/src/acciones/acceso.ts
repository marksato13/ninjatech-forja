"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import QRCode from "qrcode";
import { z } from "zod";
import { atender } from "../accion.ts";
import { ErrorDeApi, leerError, pedir } from "../api.ts";
import { COOKIE, OPCIONES, SEGUNDOS_DEL_PASO, vidaDelAcceso } from "../cookies.ts";
import { destinoSeguro } from "../destino.ts";
import { urlDeLaApi } from "../entorno.ts";
import type { EstadoDeFormulario } from "../estado.ts";
import { Yo } from "../sesion.ts";

export type EstadoDeEntrada = EstadoDeFormulario & {
  paso?: "codigo" | "inscribir";
  /** Solo al inscribir el segundo factor. */
  secreto?: string;
  qr?: { lado: number; trazo: string };
};

const SIN_SERVICIO = "El servicio no responde. Vuelva a intentarlo en unos minutos.";

async function publicar(ruta: string, cuerpo: object): Promise<Response | null> {
  return fetch(urlDeLaApi(ruta), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cuerpo),
    cache: "no-store",
    signal: AbortSignal.timeout(15_000),
  }).catch(() => null);
}

/** El código QR como un solo trazo: no hace falta insertar HTML ajeno en la página. */
function dibujarQr(uri: string): { lado: number; trazo: string } {
  const { size, data } = QRCode.create(uri, { errorCorrectionLevel: "M" }).modules;
  let trazo = "";
  for (let i = 0; i < data.length; i++) if (data[i]) trazo += `M${i % size} ${Math.floor(i / size)}h1v1h-1z`;
  return { lado: size, trazo };
}

export async function entrar(_: EstadoDeEntrada, datos: FormData): Promise<EstadoDeEntrada> {
  const r = await publicar("/auth/entrar", { correo: datos.get("correo"), clave: datos.get("clave") });
  if (!r || r.status >= 500) return { error: SIN_SERVICIO };
  if (r.status === 422) return { error: "Escriba un correo válido y su clave." };
  if (!r.ok) return { error: (await leerError(r)).message };
  const { paso, token_preautenticacion: token } = await r.json();
  (await cookies()).set(COOKIE.paso, token, { ...OPCIONES, sameSite: "strict", maxAge: SEGUNDOS_DEL_PASO });
  if (paso === "verificar_mfa") return { paso: "codigo" };
  try {
    const { secreto, uri } = await (await pedir("/auth/mfa/inscribir", { metodo: "POST", token })).json();
    return { paso: "inscribir", secreto, qr: dibujarQr(uri) };
  } catch (error) {
    if (error instanceof ErrorDeApi) return { error: error.message };
    throw error;
  }
}

export async function verificarCodigo(previo: EstadoDeEntrada, datos: FormData): Promise<EstadoDeEntrada> {
  const galletas = await cookies();
  const token = galletas.get(COOKIE.paso)?.value;
  const codigo = String(datos.get("codigo") ?? "").replace(/\s/g, "");
  if (!token) return { ...previo, error: "Pasaron más de 5 minutos. Vuelva a escribir su clave." };
  if (!/^[0-9]{6}$/.test(codigo)) return { ...previo, error: "Escriba los 6 números de su aplicación." };
  let tokens;
  let yo;
  try {
    tokens = await (await pedir("/auth/mfa/verificar", { metodo: "POST", cuerpo: { codigo }, token })).json();
    yo = Yo.parse(await (await pedir("/auth/yo", { token: tokens.token_acceso })).json());
  } catch (error) {
    if (!(error instanceof ErrorDeApi)) throw error;
    const mensaje =
      error.estado === 401 ? "El código no es correcto o ya se usó. Espere al siguiente y escríbalo." : error.message;
    return { ...previo, error: mensaje };
  }
  galletas.delete({ name: COOKIE.paso, ...OPCIONES });
  if (yo.membresias.length === 0) {
    await pedir("/auth/salir", { metodo: "POST", token: tokens.token_acceso });
    return { ...previo, error: "Su cuenta no tiene acceso a ninguna empresa. Pida ayuda a quien le invitó." };
  }
  const anterior = galletas.get(COOKIE.empresa)?.value;
  const empresa = yo.membresias.find((m) => m.organizacion_id === anterior) ?? yo.membresias[0]!;
  galletas.set(COOKIE.acceso, tokens.token_acceso, { ...OPCIONES, maxAge: vidaDelAcceso(tokens.expira_en_segundos) });
  galletas.set(COOKIE.refresco, tokens.token_refresco, OPCIONES);
  galletas.set(COOKIE.empresa, empresa.organizacion_id, OPCIONES);
  redirect(destinoSeguro(datos.get("volver")));
}

const Activacion = z
  .object({
    token: z.string().min(20, "Al enlace le falta una parte. Ábralo de nuevo desde el mensaje que recibió."),
    clave: z.string().min(12, "Use 12 caracteres o más").max(128, "No puede pasar de 128 caracteres"),
    repetida: z.string(),
  })
  .refine((v) => v.clave === v.repetida, { path: ["repetida"], message: "No coincide con la clave" });

export async function activar(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Activacion, async ({ token, clave }) => {
    const r = await publicar("/auth/activar", { token, clave });
    if (!r) return { error: SIN_SERVICIO };
    if (!r.ok) return { error: (await leerError(r)).message };
    redirect("/entrar?cuenta=activada");
  });
}

export async function salir(): Promise<void> {
  try {
    await pedir("/auth/salir", { metodo: "POST" });
  } catch (error) {
    // Aunque el servicio falle, este navegador se queda sin tokens.
    if (!(error instanceof ErrorDeApi) && !(error instanceof TypeError)) throw error;
  }
  const galletas = await cookies();
  for (const name of [COOKIE.acceso, COOKIE.refresco]) galletas.delete({ name, ...OPCIONES });
  redirect("/entrar");
}
