import "server-only";
import { leer } from "@forja/panel/api";
import type { Tono } from "@forja/panel/componentes/Estado";
import { cache } from "react";
import { z } from "zod";

export const ESTADOS = ["recibida", "en_curso", "esperando_cliente", "resuelta"] as const;

const Solicitud = z.object({
  id: z.string(),
  numero: z.number(),
  asunto: z.string(),
  estado: z.enum(ESTADOS),
  cliente: z.string(),
  cliente_id: z.string(),
  creada_en: z.string(),
  actualizada_en: z.string(),
});
export type Solicitud = z.output<typeof Solicitud>;

const lista = <E extends z.ZodType>(fila: E) => z.object({ filas: z.array(fila), hay_mas: z.boolean() });

const Documento = z.object({ id: z.string(), nombre: z.string(), tamano: z.number(), cliente: z.string(), creado_en: z.string() });

const Cobro = z.object({
  id: z.string(),
  concepto: z.string(),
  moneda: z.string(),
  importe: z.string(),
  vence_el: z.string(),
  estado: z.enum(["pendiente", "vencido", "pagado", "anulado"]),
  pagado_el: z.string().nullable(),
  referencia: z.string().nullable(),
  cliente: z.string(),
});
export type Cobro = z.output<typeof Cobro>;

const Resumen = z.object({
  vista: z.enum(["equipo", "cliente"]),
  permisos: z.array(z.string()),
  cliente: z.string().nullable(),
  esperan_respuesta: z.number(),
  abiertas: z.number(),
  por_pagar: z.array(z.object({ moneda: z.string(), total: z.string(), vencido: z.string() })),
});

const Cliente = z.object({ id: z.string(), ruc: z.string(), razon_social: z.string() });

/** Qué puede hacer quien mira. Aquí solo decide qué se dibuja: quien autoriza es la API. */
export const resumen = cache(() => leer("/portal/resumen", Resumen));

export const solicitudes = (ver: string, pagina = 1) =>
  leer(`/portal/solicitudes?${new URLSearchParams({ ver, pagina: String(pagina) })}`, lista(Solicitud));

export const solicitud = cache((id: string) =>
  leer(
    `/portal/solicitudes/${encodeURIComponent(id)}`,
    Solicitud.extend({
      mensajes: z.array(z.object({ id: z.string(), autor: z.string(), del_equipo: z.boolean(), texto: z.string(), creado_en: z.string() })),
    }),
  ),
);

export const documentos = (pagina = 1) => leer(`/portal/documentos?pagina=${pagina}`, lista(Documento));
export const cobros = (ver: "pendientes" | "todos", pagina = 1) => leer(`/portal/cobros?ver=${ver}&pagina=${pagina}`, lista(Cobro));
export const clientes = () => leer("/clientes", z.array(Cliente));
export const cliente = cache((id: string) => leer(`/clientes/${encodeURIComponent(id)}`, Cliente));
export const personas = (id: string) =>
  leer(
    `/portal/clientes/${encodeURIComponent(id)}/personas`,
    z.array(z.object({ membresia_id: z.string(), nombre: z.string(), correo: z.string(), estado: z.enum(["invitada", "activa", "desactivada"]) })),
  );

/** El mismo estado se nombra según quién lo lee. */
export function estadoDeSolicitud(estado: Solicitud["estado"], vista: "equipo" | "cliente"): { tono: Tono; texto: string } {
  const paraElEquipo = vista === "equipo";
  switch (estado) {
    case "recibida":
      return { tono: paraElEquipo ? "aviso" : "neutro", texto: paraElEquipo ? "Sin atender" : "Recibida" };
    case "en_curso":
      return { tono: "activo", texto: "En curso" };
    case "esperando_cliente":
      return { tono: paraElEquipo ? "neutro" : "aviso", texto: paraElEquipo ? "Espera al cliente" : "Espera su respuesta" };
    case "resuelta":
      return { tono: "correcto", texto: "Resuelta" };
  }
}

export const ESTADO_DE_COBRO: Record<Cobro["estado"], { tono: Tono; texto: string }> = {
  pendiente: { tono: "neutro", texto: "Por pagar" },
  vencido: { tono: "riesgo", texto: "Vencido" },
  pagado: { tono: "correcto", texto: "Pagado" },
  anulado: { tono: "neutro", texto: "Anulado" },
};
