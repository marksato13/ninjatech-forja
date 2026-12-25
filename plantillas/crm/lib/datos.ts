import "server-only";
import { leer } from "@forja/panel/api";
import type { Tono } from "@forja/panel/componentes/Estado";
import { dinero } from "@forja/panel/formato";
import { cache } from "react";
import { z } from "zod";

const lista = <E extends z.ZodType>(fila: E) => z.object({ filas: z.array(fila), hay_mas: z.boolean() });
const Opcion = z.object({ clave: z.string(), nombre: z.string() });

const Resumen = z.object({
  permisos: z.array(z.string()),
  etapas: z.array(Opcion),
  motivos: z.array(z.string()),
  equipo: z.array(Opcion),
  sin_responsable: z.number(),
  detenidas: z.number(),
  envios_fallidos: z.number(),
});

const Oportunidad = z.object({
  id: z.string(),
  titulo: z.string(),
  contacto_id: z.string(),
  contacto: z.string(),
  empresa: z.string().nullable(),
  etapa: z.string(),
  estado: z.enum(["abierta", "ganada", "perdida"]),
  responsable_id: z.string().nullable(),
  responsable: z.string().nullable(),
  moneda: z.string(),
  importe: z.string().nullable(),
  cierre_previsto: z.string().nullable(),
  creada_en: z.string(),
  cerrada_en: z.string().nullable(),
  dias_en_etapa: z.number(),
  detenida: z.boolean(),
  proxima: z.object({ titulo: z.string(), vence_el: z.string(), vencida: z.boolean() }).nullable(),
});
export type Oportunidad = z.output<typeof Oportunidad>;

const Actividad = z.object({
  id: z.string(),
  tipo: z.enum(["llamada", "reunion", "nota", "correo", "interesado", "cambio"]),
  texto: z.string(),
  autor: z.string().nullable(),
  ocurrida_en: z.string(),
  asunto: z.string().nullable(),
  envio: z.enum(["pendiente", "enviando", "enviado", "fallido", "descartado"]).nullable(),
});
export type Actividad = z.output<typeof Actividad>;

const Ficha = Oportunidad.extend({
  correo: z.string().nullable(),
  telefono: z.string().nullable(),
  no_escribir: z.boolean(),
  motivo_perdida: z.string().nullable(),
  actividades: z.array(Actividad),
});
export type Ficha = z.output<typeof Ficha>;

const Columna = z.object({
  etapa: z.string(),
  cuantas: z.number(),
  totales: z.array(z.object({ moneda: z.string(), importe: z.string() })),
  filas: z.array(Oportunidad),
});
export type Columna = z.output<typeof Columna>;

const Contacto = z.object({
  id: z.string(),
  nombre: z.string(),
  empresa: z.string().nullable(),
  correo: z.string().nullable(),
  telefono: z.string().nullable(),
  origen: z.string(),
  no_escribir: z.boolean(),
  abiertas: z.number(),
});

const Tarea = z.object({
  id: z.string(),
  titulo: z.string(),
  vence_el: z.string(),
  cuando: z.enum(["vencida", "hoy", "despues"]),
  contacto_id: z.string(),
  contacto: z.string(),
  telefono: z.string().nullable(),
  oportunidad_id: z.string().nullable(),
  responsable: z.string().nullable(),
});
export type Tarea = z.output<typeof Tarea>;

const Envio = z.object({
  id: z.string(),
  canal: z.string(),
  asunto: z.string(),
  destino: z.string(),
  contacto_id: z.string().nullable(),
  contacto: z.string().nullable(),
  estado: z.enum(["pendiente", "enviando", "enviado", "fallido", "descartado"]),
  intentos: z.number(),
  ultimo_error: z.string().nullable(),
  creado_en: z.string(),
});

const consulta = (valores: Record<string, string | number>) => new URLSearchParams(Object.entries(valores).map(([k, v]) => [k, String(v)]));

/** Qué puede hacer quien mira. Aquí solo decide qué se dibuja: quien autoriza es la API. */
export const resumen = cache(async () => {
  const r = await leer("/crm/resumen", Resumen);
  return {
    ...r,
    puede: (permiso: string) => r.permisos.includes(permiso),
    etapa: (clave: string) => r.etapas.find((e) => e.clave === clave)?.nombre ?? clave,
  };
});
export type Resumen = Awaited<ReturnType<typeof resumen>>;

export const tablero = (ver: string) => leer(`/crm/tablero?${consulta({ ver })}`, z.array(Columna));
export const oportunidades = (estado: string, ver: string, pagina: number) =>
  leer(`/crm/oportunidades?${consulta({ estado, ver, pagina })}`, lista(Oportunidad));
export const oportunidad = cache((id: string) => leer(`/crm/oportunidades/${encodeURIComponent(id)}`, Ficha));

export const contactos = (q: string, pagina: number) => leer(`/crm/contactos?${consulta({ q, pagina })}`, lista(Contacto));
export const contacto = cache((id: string) =>
  leer(
    `/crm/contactos/${encodeURIComponent(id)}`,
    Contacto.extend({ oportunidades: z.array(Oportunidad), actividades: z.array(Actividad) }),
  ),
);

export const tareas = (filtro: { ver: "mias" | "todas"; pagina?: number; oportunidad_id?: string; contacto_id?: string }) =>
  leer(`/crm/tareas?${consulta(filtro)}`, lista(Tarea));
export const envios = (ver: string, pagina: number) => leer(`/crm/envios?${consulta({ ver, pagina })}`, lista(Envio));
export const fuentes = () =>
  leer(
    "/crm/fuentes",
    z.array(z.object({ id: z.string(), nombre: z.string(), creada_en: z.string(), ultimo_uso: z.string().nullable(), cerrada: z.boolean() })),
  );

type Marca = { tono: Tono; texto: string };

export const ESTADO_DE_ENVIO: Record<z.output<typeof Envio>["estado"], Marca> = {
  pendiente: { tono: "activo", texto: "En espera" },
  enviando: { tono: "activo", texto: "Enviando" },
  enviado: { tono: "correcto", texto: "Enviado" },
  fallido: { tono: "riesgo", texto: "No se pudo enviar" },
  descartado: { tono: "neutro", texto: "Descartado" },
};

export const ESTADO_DE_TAREA: Record<Exclude<Tarea["cuando"], "despues">, Marca> = {
  vencida: { tono: "riesgo", texto: "Vencida" },
  hoy: { tono: "aviso", texto: "Hoy" },
};

export const importeDe = (o: Pick<Oportunidad, "importe" | "moneda">) => (o.importe ? dinero(o.importe, o.moneda) : "Sin importe");
