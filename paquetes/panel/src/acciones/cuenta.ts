"use server";

import { refresh } from "next/cache";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { z } from "zod";
import { atender, texto } from "../accion.ts";
import { pedir } from "../api.ts";
import { COOKIE, OPCIONES } from "../cookies.ts";
import type { EstadoDeFormulario } from "../estado.ts";
import { sesionActual } from "../sesion.ts";

const Id = z.object({ id: z.uuid() });

export async function cerrarSesion(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/auth/sesiones/${id}/cerrar`, { metodo: "POST" });
    refresh();
    return { hecho: "Sesión cerrada." };
  });
}

export async function cambiarClave(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = z.object({ clave_nueva: z.string().min(12, "Use 12 caracteres o más").max(128) });
  return atender(datos, esquema, async ({ clave_nueva }) => {
    await pedir("/auth/clave", { metodo: "POST", cuerpo: { clave_nueva } });
    refresh();
    return { hecho: "Clave cambiada. Cerramos sus otras sesiones." };
  });
}

export async function elegirEmpresa(datos: FormData): Promise<void> {
  const { membresias } = await sesionActual();
  const elegida = membresias.find((m) => m.organizacion_id === datos.get("empresa"));
  if (elegida) (await cookies()).set(COOKIE.empresa, elegida.organizacion_id, OPCIONES);
  redirect("/");
}

export async function invitarAlEquipo(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = z.object({
    nombre: texto(2, 200, "Escriba el nombre"),
    correo: z.email("Escriba un correo como nombre@empresa.pe"),
    rol: z.enum(["admin", "usuario"], "Elija un rol"),
  });
  return atender(datos, esquema, async (cuerpo) => {
    const r = await (await pedir("/miembros", { metodo: "POST", cuerpo })).json();
    refresh();
    return { hecho: `${cuerpo.nombre} ya forma parte del equipo.`, tokenDeActivacion: r.token_activacion ?? undefined };
  });
}

/** Sirve para el equipo y para las personas de un cliente: ambas son membresías. */
export async function quitarAcceso(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/miembros/${id}/desactivar`, { metodo: "POST" });
    refresh();
    return { hecho: "Acceso retirado. Ya no puede entrar." };
  });
}
