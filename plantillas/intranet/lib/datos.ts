import "server-only";
import { leer } from "@forja/panel/api";
import type { Tono } from "@forja/panel/componentes/Estado";
import { cache } from "react";
import { z } from "zod";

const lista = <E extends z.ZodType>(fila: E) => z.object({ filas: z.array(fila), hay_mas: z.boolean() });

const Resumen = z.object({
  permisos: z.array(z.string()),
  area: z.string().nullable(),
  areas: z.array(z.string()),
  tramites_por_decidir: z.number(),
  comunicados_por_confirmar: z.number(),
  documentos_por_aprobar: z.number(),
});

const Persona = z.object({
  id: z.string(),
  membresia_id: z.string(),
  nombre: z.string(),
  correo: z.string(),
  rol: z.enum(["admin", "usuario"]).catch("usuario"),
  con_acceso: z.boolean(),
  area: z.string().nullable(),
  cargo: z.string().nullable(),
  telefono: z.string().nullable(),
  jefe_id: z.string().nullable(),
  jefe: z.string().nullable(),
});

const Documento = z.object({
  id: z.string(),
  titulo: z.string(),
  vigente: z.number().nullable(),
  vigente_desde: z.string().nullable(),
  pendiente: z.number().nullable(),
});

const Version = z.object({
  numero: z.number(),
  estado: z.enum(["pendiente", "vigente", "reemplazada", "rechazada"]),
  nombre: z.string(),
  tamano: z.number(),
  subida_por: z.string(),
  subida_en: z.string(),
  resuelta_por: z.string().nullable(),
  resuelta_en: z.string().nullable(),
  motivo: z.string().nullable(),
  puede_resolver: z.boolean(),
});

const Tramite = z.object({
  id: z.string(),
  nombre_flujo: z.string(),
  asunto: z.string(),
  estado: z.enum(["en_curso", "aprobado", "rechazado", "cancelado"]),
  solicitante: z.string(),
  creado_en: z.string(),
  paso: z.string().nullable(),
  vence_el: z.string().nullable(),
  vencido: z.boolean(),
});
export type Tramite = z.output<typeof Tramite>;

const Paso = z.object({
  orden: z.number(),
  nombre: z.string(),
  aprueba: z.string(),
  vence_el: z.string().nullable(),
  vencido: z.boolean(),
  decision: z.enum(["aprobado", "rechazado"]).nullable(),
  comentario: z.string().nullable(),
  decidido_por: z.string().nullable(),
  decidido_en: z.string().nullable(),
});

const Comunicado = z.object({
  id: z.string(),
  titulo: z.string(),
  area: z.string().nullable(),
  autor: z.string(),
  publicado_en: z.string(),
  por_confirmar: z.boolean(),
});

/** Qué puede hacer quien mira. Aquí solo decide qué se dibuja: quien autoriza es la API. */
export const resumen = cache(async () => {
  const r = await leer("/intranet/resumen", Resumen);
  return { ...r, puede: (permiso: string) => r.permisos.includes(permiso) };
});

export const personas = (area = "") => leer(`/intranet/personas?${new URLSearchParams(area && { area })}`, z.array(Persona));
export const persona = cache((id: string) => leer(`/intranet/personas/${encodeURIComponent(id)}`, Persona));

export const documentos = (ver: string, pagina = 1) =>
  leer(`/intranet/documentos?${new URLSearchParams({ ver, pagina: String(pagina) })}`, lista(Documento));
export const documento = cache((id: string) =>
  leer(`/intranet/documentos/${encodeURIComponent(id)}`, Documento.extend({ versiones: z.array(Version) })),
);

export const flujos = () =>
  leer("/intranet/flujos", z.array(z.object({ clave: z.string(), nombre: z.string(), ayuda: z.string(), pasos: z.array(z.string()) })));
export const tramites = (ver: string, pagina = 1) =>
  leer(`/intranet/tramites?${new URLSearchParams({ ver, pagina: String(pagina) })}`, lista(Tramite));
export const tramite = cache((id: string) =>
  leer(
    `/intranet/tramites/${encodeURIComponent(id)}`,
    Tramite.extend({ detalle: z.string(), pasos: z.array(Paso), puede_decidir: z.boolean(), puede_cancelar: z.boolean() }),
  ),
);

export const comunicados = (pagina = 1) => leer(`/intranet/comunicados?pagina=${pagina}`, lista(Comunicado));
export const comunicado = cache((id: string) =>
  leer(
    `/intranet/comunicados/${encodeURIComponent(id)}`,
    Comunicado.extend({
      texto: z.string(),
      pide_confirmar: z.boolean(),
      destinatarios: z.number().nullable(),
      faltan: z.array(z.string()).nullable(),
    }),
  ),
);

export const buscar = (q: string) =>
  leer(
    `/intranet/buscar?${new URLSearchParams({ q })}`,
    z.object({ personas: z.array(Persona), documentos: z.array(Documento), comunicados: z.array(Comunicado) }),
  );

type Marca = { tono: Tono; texto: string };

export const ESTADO_DE_VERSION: Record<z.output<typeof Version>["estado"], Marca> = {
  pendiente: { tono: "aviso", texto: "Espera aprobación" },
  vigente: { tono: "correcto", texto: "Vigente" },
  reemplazada: { tono: "neutro", texto: "Reemplazada" },
  rechazada: { tono: "riesgo", texto: "Rechazada" },
};

export function estadoDeTramite(t: Pick<Tramite, "estado" | "vencido">): Marca {
  if (t.vencido) return { tono: "riesgo", texto: "Sin respuesta a tiempo" };
  return {
    en_curso: { tono: "activo", texto: "En curso" } as const,
    aprobado: { tono: "correcto", texto: "Aprobado" } as const,
    rechazado: { tono: "riesgo", texto: "Rechazado" } as const,
    cancelado: { tono: "neutro", texto: "Cancelado" } as const,
  }[t.estado];
}
