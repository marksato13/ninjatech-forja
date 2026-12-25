"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import QRCode from "qrcode";
import { z } from "zod";
import { atender } from "../accion.ts";
import { ErrorDeApi, leerError, pedir, pedirSinSesion } from "../api.ts";
import { COOKIE, OPCIONES, SEGUNDOS_DEL_PASO } from "../cookies.ts";
import { destinoSeguro } from "../destino.ts";
import type { EstadoDeFormulario } from "../estado.ts";
import { guardarSesion } from "../sesion.ts";

export type EstadoDeEntrada = EstadoDeFormulario & {
  paso?: "codigo" | "inscribir";
  /** Solo al inscribir el segundo factor. */
  secreto?: string;
  qr?: { lado: number; trazo: string };
};

const SIN_SERVICIO = "El servicio no responde. Vuelva a intentarlo en unos minutos.";

/** El código QR como un solo trazo: no hace falta insertar HTML ajeno en la página. */
function dibujarQr(uri: string): { lado: number; trazo: string } {
  const { size, data } = QRCode.create(uri, { errorCorrectionLevel: "M" }).modules;
  let trazo = "";
  for (let i = 0; i < data.length; i++) if (data[i]) trazo += `M${i % size} ${Math.floor(i / size)}h1v1h-1z`;
  return { lado: size, trazo };
}

export async function entrar(_: EstadoDeEntrada, datos: FormData): Promise<EstadoDeEntrada> {
  const r = await pedirSinSesion("/auth/entrar", { correo: datos.get("correo"), clave: datos.get("clave") });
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
  let conEmpresa;
  try {
    const tokens = await (await pedir("/auth/mfa/verificar", { metodo: "POST", cuerpo: { codigo }, token })).json();
    conEmpresa = await guardarSesion(tokens);
  } catch (error) {
    if (!(error instanceof ErrorDeApi)) throw error;
    const mensaje =
      error.estado === 401 ? "El código no es correcto o ya se usó. Espere al siguiente y escríbalo." : error.message;
    return { ...previo, error: mensaje };
  }
  galletas.delete({ name: COOKIE.paso, ...OPCIONES });
  if (!conEmpresa) return { ...previo, error: "Su cuenta no tiene acceso a ninguna empresa. Pida ayuda a quien le invitó." };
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
    const r = await pedirSinSesion("/auth/activar", { token, clave });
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
