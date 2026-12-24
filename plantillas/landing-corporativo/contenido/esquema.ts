import { HEXADECIMAL, problemasDeMarca } from "@forja/tokens/marca";
import { z } from "zod";
import { rucValido } from "./ruc";

/**
 * Esquema del contenido de un sitio.
 *
 * Esta es la frontera entre la plantilla y el cliente. Adaptar la plantilla a un
 * cliente nuevo consiste en escribir un `sitio.json` que cumpla este esquema.
 *
 * Se valida en tiempo de construcción: un contenido incompleto o mal escrito
 * rompe el build, no la presentación delante del cliente. Un campo que no existe
 * también lo rompe: así una errata no deja un dato fuera de la página en silencio.
 */

/** Una acción que el visitante puede ejecutar. Nunca es decorativa. */
const Accion = z.strictObject({
  /** Texto del botón. Debe nombrar la acción concreta, no "Más información". */
  etiqueta: z.string().min(1),
  /** Destino real: ancla a una sección que existe, archivo de `public/`, tel:, mailto: o URL. */
  destino: z.string().min(1),
  /** `principal` se reserva a una sola acción por pantalla. */
  enfasis: z.enum(["principal", "secundaria"]).default("secundaria"),
});

const Servicio = z.strictObject({
  titulo: z.string().min(1),
  /** Qué resuelve, en lenguaje del cliente. Sin adjetivos de catálogo. */
  descripcion: z.string().min(1),
  /** Si existe, el título enlaza a esta dirección. */
  destino: z.string().min(1).optional(),
});

/**
 * Un dato verificable. No hay sitio en este esquema para cifras inventadas:
 * si no existe `fuente`, la cifra no se publica.
 */
const Cifra = z.strictObject({
  valor: z.string().min(1),
  etiqueta: z.string().min(1),
  fuente: z.string().min(1),
});

/** Testimonio real. `persona` y `empresa` deben ser verificables. */
const Testimonio = z.strictObject({
  cita: z.string().min(1),
  persona: z.string().min(1),
  cargo: z.string().min(1),
  empresa: z.string().min(1),
  /** Dónde consta: enlace, correo de autorización o número de contrato. */
  respaldo: z.string().min(1),
});

/** Pregunta que un cliente real hizo. Las genéricas restan confianza. */
const Pregunta = z.strictObject({
  pregunta: z.string().min(1),
  respuesta: z.string().min(1),
});

const Color = z.string().regex(HEXADECIMAL, { error: "Usa el formato #rrggbb", abort: true });

const Colores = z
  .strictObject({
    /** Acción principal y enlaces. */
    acento: Color.optional(),
    /** Texto, titulares y bloque de cierre. */
    tinta: Color.optional(),
  })
  .superRefine((colores, contexto) => {
    for (const message of problemasDeMarca(colores)) contexto.addIssue({ code: "custom", message });
  });

const Marca = z.strictObject({
  nombre: z.string().min(1),
  /** Frase corta que explica a qué se dedica. Aparece junto al nombre. */
  descriptor: z.string().min(1),
  /** Si falta, se escribe el nombre. El tamaño evita que la página salte al cargar. */
  logotipo: z
    .strictObject({
      /** Archivo de `public/`, con la barra inicial: `/logotipo.svg`. */
      ruta: z.string().startsWith("/"),
      ancho: z.number().int().positive(),
      alto: z.number().int().positive(),
    })
    .optional(),
  /** Colores del cliente. Los que falten quedan con los de `paquetes/tokens`. */
  colores: Colores.default({}),
});

const Contacto = z.strictObject({
  correo: z.string().email(),
  /** Un solo número, sin anexo: de aquí sale el enlace para llamar. */
  telefono: z
    .string()
    .regex(/^\+?[\d ()-]{6,20}$/, "Escribe un solo número, sin anexo")
    .optional(),
  /** Con código de país: `+51 …`. Sin él, el enlace de WhatsApp no abre. */
  whatsapp: z
    .string()
    .regex(/^\+[\d ()-]{8,20}$/, "Escribe un solo número con código de país, como +51 …")
    .optional(),
  direccion: z.string().optional(),
  ciudad: z.string().optional(),
  /** RUC, si el cliente lo quiere visible. Una errata detiene la construcción. */
  identificacionFiscal: z.string().refine(rucValido, "El RUC no es válido: revisa los 11 dígitos").optional(),
});

/** Diagrama de la portada: lo que se revisa u ofrece, agrupado en ramas. */
const Plano = z.strictObject({
  titulo: z.string().min(1),
  /** De dónde salen las ramas. */
  centro: z.string().min(1),
  ramas: z
    .array(z.strictObject({ nombre: z.string().min(1), elementos: z.array(z.string().min(1)).min(1).max(4) }))
    .min(2)
    .max(4),
});

/**
 * Identificador para enlazar la sección. Si falta, es su `tipo`.
 * Solo hace falta cuando un tipo se repite.
 */
const ancla = z
  .string()
  .regex(/^[a-z][a-z0-9-]*$/)
  .optional();

/**
 * Secciones de la portada. El **orden del arreglo es el orden en pantalla**:
 * la narrativa del sitio se decide aquí, no en el código.
 *
 * Nada obliga a usarlas todas. Una sección que el cliente no puede llenar con
 * material real se omite; una sección vacía o rellenada a la fuerza hace más
 * daño que su ausencia.
 */
const Seccion = z.discriminatedUnion("tipo", [
  z.strictObject({
    tipo: z.literal("portada"),
    ancla,
    titular: z.string().min(1),
    entrada: z.string().min(1),
    acciones: z.array(Accion).max(2).default([]),
    plano: Plano.optional(),
  }),
  z.strictObject({
    tipo: z.literal("servicios"),
    ancla,
    titulo: z.string().min(1),
    introduccion: z.string().optional(),
    elementos: z.array(Servicio).min(1),
  }),
  z.strictObject({
    tipo: z.literal("cifras"),
    ancla,
    titulo: z.string().min(1),
    elementos: z.array(Cifra).min(1),
  }),
  z.strictObject({
    tipo: z.literal("testimonios"),
    ancla,
    titulo: z.string().min(1),
    elementos: z.array(Testimonio).min(1),
  }),
  z.strictObject({
    tipo: z.literal("preguntas"),
    ancla,
    titulo: z.string().min(1),
    elementos: z.array(Pregunta).min(1),
  }),
  z.strictObject({
    tipo: z.literal("texto"),
    ancla,
    titulo: z.string().min(1),
    cuerpo: z.array(z.string().min(1)).min(1),
  }),
  z.strictObject({
    tipo: z.literal("llamada"),
    ancla,
    titular: z.string().min(1),
    entrada: z.string().optional(),
    acciones: z.array(Accion).min(1).max(2),
  }),
]);

/** Un elemento de navegación debe apuntar a algo que exista. */
const Navegacion = z.strictObject({
  etiqueta: z.string().min(1),
  /** Ancla a una sección presente, `/`, archivo de `public/`, tel:, mailto: o URL. */
  destino: z.string().min(1),
});

export const EsquemaSitio = z.strictObject({
  marca: Marca,
  contacto: Contacto,

  /** Metadatos para buscadores y para compartir en redes. */
  seo: z.strictObject({
    titulo: z.string().min(1).max(60),
    descripcion: z.string().min(1).max(160),
    /** URL absoluta del sitio en producción. */
    url: z.string().url(),
    idioma: z.string().default("es-PE"),
    /** Archivo de `public/`, con la barra inicial. */
    imagenCompartir: z.string().startsWith("/").optional(),
  }),

  navegacion: z.array(Navegacion).min(1).max(7),
  portada: z.array(Seccion).min(1),

  pie: z.strictObject({
    /** Nombre legal, si difiere del comercial. */
    razonSocial: z.string().optional(),
    enlaces: z.array(Navegacion).default([]),
    redes: z.array(z.strictObject({ red: z.string(), url: z.string().url() })).default([]),
  }),
});

export type Sitio = z.infer<typeof EsquemaSitio>;
export type SeccionSitio = z.infer<typeof Seccion>;
export type AccionSitio = z.infer<typeof Accion>;
export type PlanoSitio = z.infer<typeof Plano>;

/** Identificador de la sección en la página. */
export const anclaDe = (seccion: SeccionSitio): string => seccion.ancla ?? seccion.tipo;
