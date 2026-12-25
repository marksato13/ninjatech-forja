import { cargar } from "./cargar.ts";
import { EsquemaPortafolio } from "./esquema.ts";

const base = cargar(process.env.CONTENIDO ?? "contenido/portafolio.json");

/** `DISENO` permite ver el mismo contenido con otro diseño sin editarlo. */
export const sitio = process.env.DISENO ? EsquemaPortafolio.parse({ ...base, diseno: process.env.DISENO }) : base;

export const archivo = (ruta: string): string => `${process.env.RUTA_BASE ?? ""}${ruta}`;
export const enlaceWhatsApp = (numero: string): string => `https://wa.me/${numero.replace(/\D/g, "")}`;
