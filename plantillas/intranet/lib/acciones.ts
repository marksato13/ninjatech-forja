"use server";

import { atender, texto } from "@forja/panel/accion";
import { pedir } from "@forja/panel/api";
import type { EstadoDeFormulario } from "@forja/panel/estado";
import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { z } from "zod";

const Id = z.object({ id: z.uuid() });
const Archivo = z.file().min(1, "Elija un archivo").max(10 * 1024 * 1024, "El archivo pasa de 10 MB");
const opcional = (maximo: number) => z.string().trim().max(maximo, `No puede pasar de ${maximo} caracteres`);

/** Aprobar o rechazar. Para rechazar hay que decir por qué. */
const Decision = Id.extend({
  decision: z.enum(["aprobar", "rechazar"], "Elija qué decide"),
  motivo: opcional(1000),
}).refine((v) => v.decision === "aprobar" || v.motivo, { path: ["motivo"], message: "Escriba por qué lo rechaza" });

// ---- Trámites

export async function pedirTramite(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = z.object({
    flujo: z.string(),
    asunto: texto(3, 160, "Escriba el asunto, con 3 letras o más"),
    detalle: texto(1, 4000, "Escriba el detalle"),
  });
  return atender(datos, esquema, async (cuerpo) => {
    const { id } = await (await pedir("/intranet/tramites", { metodo: "POST", cuerpo })).json();
    redirect(`/tramites/${id}`);
  });
}

export async function decidirTramite(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Decision, async ({ id, decision, motivo }) => {
    const cuerpo = { aprobar: decision === "aprobar", comentario: motivo };
    await pedir(`/intranet/tramites/${id}/decidir`, { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Decisión guardada." };
  });
}

export async function cancelarTramite(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/intranet/tramites/${id}/cancelar`, { metodo: "POST" });
    refresh();
    return { hecho: "Trámite cancelado." };
  });
}

// ---- Documentos

export async function proponerDocumento(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = z.object({ titulo: texto(3, 200, "Escriba el título, con 3 letras o más"), archivo: Archivo });
  return atender(datos, esquema, async ({ titulo, archivo }) => {
    const cuerpo = new FormData();
    cuerpo.set("titulo", titulo);
    cuerpo.set("archivo", archivo);
    const { id } = await (await pedir("/intranet/documentos", { metodo: "POST", cuerpo })).json();
    redirect(`/documentos/${id}`);
  });
}

export async function subirVersion(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Id.extend({ archivo: Archivo }), async ({ id, archivo }) => {
    const cuerpo = new FormData();
    cuerpo.set("archivo", archivo);
    await pedir(`/intranet/documentos/${id}/versiones`, { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Versión enviada. Falta que la aprueben." };
  });
}

export async function resolverVersion(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = Decision.safeExtend({ numero: z.coerce.number().int().positive() });
  return atender(datos, esquema, async ({ id, numero, decision, motivo }) => {
    const cuerpo = { aprobar: decision === "aprobar", motivo };
    await pedir(`/intranet/documentos/${id}/versiones/${numero}/resolver`, { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Decisión guardada." };
  });
}

export async function retirarDocumento(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/intranet/documentos/${id}/retirar`, { metodo: "POST" });
    redirect("/documentos");
  });
}

// ---- Comunicados

export async function publicarComunicado(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = z.object({
    titulo: texto(3, 160, "Escriba el título, con 3 letras o más"),
    texto: texto(1, 8000, "Escriba el texto"),
    area: opcional(80).transform((v) => v || null),
    pide_confirmar: z.enum(["si", "no"]).transform((v) => v === "si"),
  });
  return atender(datos, esquema, async (cuerpo) => {
    const { id } = await (await pedir("/intranet/comunicados", { metodo: "POST", cuerpo })).json();
    redirect(`/comunicados/${id}`);
  });
}

export async function confirmarLectura(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/intranet/comunicados/${id}/confirmar`, { metodo: "POST" });
    refresh();
    return { hecho: "Lectura confirmada." };
  });
}

export async function retirarComunicado(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/intranet/comunicados/${id}/retirar`, { metodo: "POST" });
    redirect("/comunicados");
  });
}

// ---- Personas

export async function guardarFicha(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = Id.extend({
    area: opcional(80),
    cargo: opcional(120),
    telefono: opcional(40),
    jefe_id: z.union([z.uuid(), z.literal("").transform(() => null)]),
  });
  return atender(datos, esquema, async ({ id, ...cuerpo }) => {
    await pedir(`/intranet/personas/${id}/ficha`, { metodo: "PUT", cuerpo });
    refresh();
    return { hecho: "Ficha guardada." };
  });
}

export async function cambiarRol(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = Id.extend({ rol: z.enum(["admin", "usuario"], "Elija un rol") });
  return atender(datos, esquema, async ({ id, rol }) => {
    await pedir(`/miembros/${id}/rol`, { metodo: "PATCH", cuerpo: { rol } });
    refresh();
    return { hecho: "Rol cambiado." };
  });
}

export async function devolverAcceso(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/intranet/personas/${id}/devolver-acceso`, { metodo: "POST" });
    refresh();
    return { hecho: "Ya puede volver a entrar." };
  });
}
