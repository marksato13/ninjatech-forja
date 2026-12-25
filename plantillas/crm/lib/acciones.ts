"use server";

import { atender, texto } from "@forja/panel/accion";
import { ErrorDeApi, pedir } from "@forja/panel/api";
import type { EstadoDeFormulario } from "@forja/panel/estado";
import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { z } from "zod";

type Respuesta = Promise<EstadoDeFormulario>;

const Id = z.object({ id: z.uuid() });
const vacioEsNulo = <E extends z.ZodType>(esquema: E) => z.preprocess((v) => (typeof v === "string" && v.trim() === "" ? null : v), esquema.nullable());
const Fecha = z.iso.date("Elija una fecha");

const DatosDeContacto = z.object({
  nombre: texto(2, 200, "Escriba el nombre, con 2 letras o más"),
  empresa: vacioEsNulo(z.string().trim().max(200)),
  correo: vacioEsNulo(z.email("Escriba un correo como nombre@empresa.com")),
  telefono: vacioEsNulo(z.string().trim().regex(/^[0-9+() .-]{6,40}$/, "Escriba el teléfono solo con números")),
});
const seLePuedeContactar = { path: ["correo"], message: "Hace falta un correo o un teléfono" };

const DatosDeOportunidad = z.object({
  titulo: texto(3, 160, "Escriba qué se vende, con 3 letras o más"),
  moneda: z.enum(["PEN", "USD"]),
  // Se queda como texto hasta la API, que lo guarda como decimal exacto.
  importe: vacioEsNulo(z.string().trim().regex(/^(?=.*[1-9])\d{1,10}(\.\d{1,2})?$/, "Escriba un importe como 1250.50")),
  cierre_previsto: vacioEsNulo(Fecha),
});

const Asociada = z.object({ contacto_id: z.uuid(), oportunidad_id: vacioEsNulo(z.uuid()) });

// ---- Contactos

export async function crearContacto(_: EstadoDeFormulario, datos: FormData): Respuesta {
  const esquema = DatosDeContacto.extend({ origen: texto(2, 80, "Escriba de dónde llegó") }).refine((v) => v.correo || v.telefono, seLePuedeContactar);
  return atender(datos, esquema, async (cuerpo) => {
    const { id } = await (await pedir("/crm/contactos", { metodo: "POST", cuerpo })).json();
    redirect(`/contactos/${id}`);
  });
}

export async function cambiarContacto(_: EstadoDeFormulario, datos: FormData): Respuesta {
  const esquema = DatosDeContacto.extend(Id.shape).refine((v) => v.correo || v.telefono, seLePuedeContactar);
  return atender(datos, esquema, async ({ id, ...cuerpo }) => {
    await pedir(`/crm/contactos/${id}`, { metodo: "PUT", cuerpo });
    refresh();
    return { hecho: "Datos guardados." };
  });
}

export async function cambiarPreferencia(_: EstadoDeFormulario, datos: FormData): Respuesta {
  const esquema = Id.extend({ no_escribir: z.enum(["si", "no"]).transform((v) => v === "si") });
  return atender(datos, esquema, async ({ id, no_escribir }) => {
    await pedir(`/crm/contactos/${id}/preferencia`, { metodo: "POST", cuerpo: { no_escribir } });
    refresh();
    return { hecho: "Guardado." };
  });
}

export async function anotar(_: EstadoDeFormulario, datos: FormData): Respuesta {
  const esquema = Asociada.extend({ tipo: z.enum(["llamada", "reunion", "nota"]), texto: texto(1, 4000, "Escriba qué se habló") });
  return atender(datos, esquema, async ({ contacto_id, ...cuerpo }) => {
    await pedir(`/crm/contactos/${contacto_id}/actividades`, { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Anotado." };
  });
}

export async function escribirCorreo(_: EstadoDeFormulario, datos: FormData): Respuesta {
  const esquema = Asociada.extend({
    asunto: texto(3, 160, "Escriba el asunto, con 3 letras o más"),
    texto: texto(1, 10000, "Escriba el correo"),
  });
  return atender(datos, esquema, async ({ contacto_id, ...cuerpo }) => {
    await pedir(`/crm/contactos/${contacto_id}/correos`, { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "En cola. Sale en unos segundos." };
  });
}

// ---- Oportunidades

export async function crearOportunidad(_: EstadoDeFormulario, datos: FormData): Respuesta {
  return atender(datos, DatosDeOportunidad.extend({ contacto_id: z.uuid() }), async (cuerpo) => {
    const { id } = await (await pedir("/crm/oportunidades", { metodo: "POST", cuerpo })).json();
    redirect(`/oportunidades/${id}`);
  });
}

export async function cambiarOportunidad(_: EstadoDeFormulario, datos: FormData): Respuesta {
  return atender(datos, DatosDeOportunidad.extend(Id.shape), async ({ id, ...cuerpo }) => {
    await pedir(`/crm/oportunidades/${id}`, { metodo: "PUT", cuerpo });
    refresh();
    return { hecho: "Datos guardados." };
  });
}

const Movimiento = Id.extend({ desde: z.string(), hasta: texto(1, 40, "Elija una etapa") });

export async function moverOportunidad(_: EstadoDeFormulario, datos: FormData): Respuesta {
  return atender(datos, Movimiento, async ({ id, ...cuerpo }) => {
    await pedir(`/crm/oportunidades/${id}/mover`, { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Etapa cambiada." };
  });
}

/** Lo mismo, soltando la tarjeta en otra columna. Devuelve qué falló, si algo falló. */
export async function soltarOportunidad(movimiento: { id: string; desde: string; hasta: string }): Promise<string | null> {
  const { id, ...cuerpo } = Movimiento.parse(movimiento);
  let error: string | null = null;
  try {
    await pedir(`/crm/oportunidades/${id}/mover`, { metodo: "POST", cuerpo });
  } catch (e) {
    if (!(e instanceof ErrorDeApi)) throw e;
    error = e.message;
  }
  // También si falló: así el tablero muestra dónde está de verdad.
  refresh();
  return error;
}

export async function cerrarOportunidad(_: EstadoDeFormulario, datos: FormData): Respuesta {
  const esquema = Id.extend({ resultado: z.enum(["ganada", "perdida"], "Elija cómo terminó"), motivo: z.string() }).refine(
    (v) => v.resultado === "ganada" || v.motivo,
    { path: ["motivo"], message: "Elija por qué se perdió" },
  );
  return atender(datos, esquema, async ({ id, ...cuerpo }) => {
    await pedir(`/crm/oportunidades/${id}/cerrar`, { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Oportunidad cerrada." };
  });
}

export async function reabrirOportunidad(_: EstadoDeFormulario, datos: FormData): Respuesta {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/crm/oportunidades/${id}/reabrir`, { metodo: "POST" });
    refresh();
    return { hecho: "Reabierta." };
  });
}

export async function asignarOportunidad(_: EstadoDeFormulario, datos: FormData): Respuesta {
  return atender(datos, Id.extend({ responsable_id: vacioEsNulo(z.uuid()) }), async ({ id, ...cuerpo }) => {
    await pedir(`/crm/oportunidades/${id}/responsable`, { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Responsable guardado." };
  });
}

// ---- Tareas

export async function crearTarea(_: EstadoDeFormulario, datos: FormData): Respuesta {
  const esquema = Asociada.extend({ titulo: texto(3, 160, "Escriba qué hay que hacer"), vence_el: Fecha });
  return atender(datos, esquema, async (cuerpo) => {
    await pedir("/crm/tareas", { metodo: "POST", cuerpo });
    refresh();
    return { hecho: "Tarea creada." };
  });
}

export async function hacerTarea(_: EstadoDeFormulario, datos: FormData): Respuesta {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/crm/tareas/${id}/hecha`, { metodo: "POST" });
    refresh();
    return { hecho: "Hecha." };
  });
}

// ---- Envíos y entradas de interesados

export async function resolverEnvio(_: EstadoDeFormulario, datos: FormData): Respuesta {
  return atender(datos, Id.extend({ que: z.enum(["reintentar", "descartar"]) }), async ({ id, que }) => {
    await pedir(`/crm/envios/${id}/${que}`, { metodo: "POST" });
    refresh();
    return { hecho: que === "reintentar" ? "En cola otra vez." : "Descartado." };
  });
}

export async function abrirFuente(_: EstadoDeFormulario, datos: FormData): Respuesta {
  return atender(datos, z.object({ nombre: texto(2, 80, "Escriba un nombre, con 2 letras o más") }), async (cuerpo) => {
    const { token } = await (await pedir("/crm/fuentes", { metodo: "POST", cuerpo })).json();
    refresh();
    return { hecho: "Entrada creada.", secreto: token };
  });
}

export async function cerrarFuente(_: EstadoDeFormulario, datos: FormData): Respuesta {
  return atender(datos, Id, async ({ id }) => {
    await pedir(`/crm/fuentes/${id}/cerrar`, { metodo: "POST" });
    refresh();
    return { hecho: "Entrada cerrada." };
  });
}
