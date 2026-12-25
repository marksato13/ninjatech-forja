"use server";

import { atender, texto } from "@forja/panel/accion";
import { pedir } from "@forja/panel/api";
import type { EstadoDeFormulario } from "@forja/panel/estado";
import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { z } from "zod";

const Id = z.object({ id: z.uuid() });
const Mensaje = texto(1, 4000, "Escriba el mensaje");
const Cliente = z.uuid("Elija el cliente");
const Fecha = z.iso.date("Elija la fecha");

export async function crearSolicitud(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = z.object({
    asunto: texto(3, 160, "Escriba el asunto, con 3 letras o más"),
    texto: Mensaje,
    cliente_id: Cliente.optional(),
  });
  return atender(datos, esquema, async (cuerpo) => {
    const { id } = await (await pedir("/portal/solicitudes", { metodo: "POST", cuerpo })).json();
    redirect(`/solicitudes/${id}`);
  });
}

export async function responder(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = Id.extend({
    texto: Mensaje,
    estado: z.enum(["en_curso", "esperando_cliente", "resuelta"]).optional(),
  });
  return atender(datos, esquema, async ({ id, ...cuerpo }) => {
    await pedir(`/portal/solicitudes/${id}/mensajes`, { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Mensaje enviado." };
  });
}

export async function subirDocumento(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = z.object({
    cliente_id: Cliente,
    archivo: z.file().min(1, "Elija un archivo").max(10 * 1024 * 1024, "El archivo pasa de 10 MB"),
  });
  return atender(datos, esquema, async ({ cliente_id, archivo }) => {
    const cuerpo = new FormData();
    cuerpo.set("cliente_id", cliente_id);
    cuerpo.set("archivo", archivo);
    await pedir("/portal/documentos", { metodo: "POST", cuerpo });
    refresh();
    return { hecho: `${archivo.name} ya está disponible para el cliente.` };
  });
}

export async function retirarDocumento(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/portal/documentos/${id}/retirar`, { metodo: "POST" });
    refresh();
    return { hecho: "Documento retirado." };
  });
}

export async function crearCobro(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = z.object({
    cliente_id: Cliente,
    concepto: texto(3, 200, "Escriba el concepto, con 3 letras o más"),
    moneda: z.enum(["PEN", "USD"]),
    // Se queda como texto hasta la API, que lo guarda como decimal exacto.
    importe: z.string().trim().regex(/^(?=.*[1-9])\d{1,10}(\.\d{1,2})?$/, "Escriba un importe como 1250.50"),
    vence_el: Fecha,
  });
  return atender(datos, esquema, async (cuerpo) => {
    await pedir("/portal/cobros", { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Cobro registrado. El cliente ya lo ve." };
  });
}

export async function marcarPagado(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = Id.extend({ pagado_el: Fecha, referencia: z.string().trim().max(100) });
  return atender(datos, esquema, async ({ id, ...cuerpo }) => {
    await pedir(`/portal/cobros/${id}/pagado`, { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Pago registrado." };
  });
}

export async function anularCobro(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/portal/cobros/${id}/anular`, { metodo: "POST" });
    refresh();
    return { hecho: "Cobro anulado." };
  });
}

export async function crearCliente(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = z.object({
    razon_social: texto(2, 200, "Escriba la razón social"),
    ruc: z.string().trim().regex(/^\d{11}$/, "El RUC tiene 11 números"),
  });
  return atender(datos, esquema, async (cuerpo) => {
    const { id } = await (await pedir("/clientes", { metodo: "POST", cuerpo })).json();
    redirect(`/clientes/${id}`);
  });
}

export async function invitarPersona(_: EstadoDeFormulario, datos: FormData): Promise<EstadoDeFormulario> {
  const esquema = z.object({
    cliente_id: Cliente,
    nombre: texto(2, 200, "Escriba el nombre"),
    correo: z.email("Escriba un correo como nombre@empresa.pe"),
  });
  return atender(datos, esquema, async ({ cliente_id, ...cuerpo }) => {
    const r = await (await pedir(`/portal/clientes/${cliente_id}/personas`, { metodo: "POST", cuerpo })).json();
    refresh();
    return { hecho: `${cuerpo.nombre} tiene acceso.`, tokenDeActivacion: r.token_activacion ?? undefined };
  });
}
