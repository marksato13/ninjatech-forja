import { z } from "zod";

/**
 * Esquema del contenido de un sitio.
 *
 * Esta es la frontera entre la plantilla y el cliente. Adaptar la plantilla a un
 * cliente nuevo consiste en escribir un `sitio.json` que cumpla este esquema.
 *
 * Se valida en tiempo de construcción: un contenido incompleto o mal escrito
 * rompe el build, no la presentación delante del cliente.
 */

/** Una acción que el visitante puede ejecutar. Nunca es decorativa. */
const Accion = z.object({
  /** Texto del botón. Debe nombrar la acción concreta, no "Más información". */
  etiqueta: z.string().min(1),
  /** Destino real: ancla a una sección que existe, ruta, tel:, mailto: o URL. */
  destino: z.string().min(1),
  /** `principal` se reserva a una sola acción por pantalla. */
  enfasis: z.enum(["principal", "secundaria"]).default("secundaria"),
});

const Servicio = z.object({
  titulo: z.string().min(1),
  /** Qué resuelve, en lenguaje del cliente. Sin adjetivos de catálogo. */
  descripcion: z.string().min(1),
  /** Nombre del icono en `paquetes/ui`. Debe decir algo del servicio. */
  icono: z.string().optional(),
  /** Si existe, el servicio enlaza a su propia página. */
  ruta: z.string().optional(),
});

/**
 * Un dato verificable. No hay sitio en este esquema para cifras inventadas:
 * si no existe `fuente`, la cifra no se publica.
 */
const Cifra = z.object({
  valor: z.string().min(1),
  etiqueta: z.string().min(1),
  fuente: z.string().min(1),
});

/** Testimonio real. `persona` y `empresa` deben ser verificables. */
const Testimonio = z.object({
  cita: z.string().min(1),
  persona: z.string().min(1),
  cargo: z.string().min(1),
  empresa: z.string().min(1),
  /** Dónde consta: enlace, correo de autorización o número de contrato. */
  respaldo: z.string().min(1),
});

/** Pregunta que un cliente real hizo. Las genéricas restan confianza. */
const Pregunta = z.object({
  pregunta: z.string().min(1),
  respuesta: z.string().min(1),
});

const Marca = z.object({
  nombre: z.string().min(1),
  /** Frase corta que explica a qué se dedica. Aparece junto al nombre. */
  descriptor: z.string().min(1),
  /** Ruta al logotipo dentro de `publico/`. */
  logotipo: z.string().optional(),
});

const Contacto = z.object({
  correo: z.string().email(),
  telefono: z.string().optional(),
  whatsapp: z.string().optional(),
  direccion: z.string().optional(),
  ciudad: z.string().optional(),
  /** RUC u otro identificador fiscal, si el cliente lo quiere visible. */
  identificacionFiscal: z.string().optional(),
});

/**
 * Secciones de la portada. El **orden del arreglo es el orden en pantalla**:
 * la narrativa del sitio se decide aquí, no en el código.
 *
 * Nada obliga a usarlas todas. Una sección que el cliente no puede llenar con
 * material real se omite; una sección vacía o rellenada a la fuerza hace más
 * daño que su ausencia.
 */
const Seccion = z.discriminatedUnion("tipo", [
  z.object({
    tipo: z.literal("portada"),
    titular: z.string().min(1),
    entrada: z.string().min(1),
    acciones: z.array(Accion).max(2).default([]),
  }),
  z.object({
    tipo: z.literal("servicios"),
    titulo: z.string().min(1),
    introduccion: z.string().optional(),
    elementos: z.array(Servicio).min(1),
  }),
  z.object({
    tipo: z.literal("cifras"),
    titulo: z.string().min(1),
    elementos: z.array(Cifra).min(1),
  }),
  z.object({
    tipo: z.literal("testimonios"),
    titulo: z.string().min(1),
    elementos: z.array(Testimonio).min(1),
  }),
  z.object({
    tipo: z.literal("preguntas"),
    titulo: z.string().min(1),
    elementos: z.array(Pregunta).min(1),
  }),
  z.object({
    tipo: z.literal("texto"),
    titulo: z.string().min(1),
    cuerpo: z.array(z.string().min(1)).min(1),
  }),
  z.object({
    tipo: z.literal("llamada"),
    titular: z.string().min(1),
    entrada: z.string().optional(),
    acciones: z.array(Accion).min(1).max(2),
  }),
]);

/** Un elemento de navegación debe apuntar a algo que exista. */
const Navegacion = z.object({
  etiqueta: z.string().min(1),
  /** Ancla a una sección presente o ruta a una página declarada en `paginas`. */
  destino: z.string().min(1),
});

const Pagina = z.object({
  ruta: z.string().startsWith("/"),
  titulo: z.string().min(1),
  descripcion: z.string().min(1),
  secciones: z.array(Seccion).min(1),
});

export const EsquemaSitio = z.object({
  marca: Marca,
  contacto: Contacto,

  /** Metadatos para buscadores y para compartir en redes. */
  seo: z.object({
    titulo: z.string().min(1).max(60),
    descripcion: z.string().min(1).max(160),
    /** URL absoluta del sitio en producción. */
    url: z.string().url(),
    idioma: z.string().default("es-PE"),
    imagenCompartir: z.string().optional(),
  }),

  navegacion: z.array(Navegacion).min(1).max(7),
  portada: z.array(Seccion).min(1),
  paginas: z.array(Pagina).default([]),

  pie: z.object({
    /** Nombre legal, si difiere del comercial. */
    razonSocial: z.string().optional(),
    enlaces: z.array(Navegacion).default([]),
    redes: z.array(z.object({ red: z.string(), url: z.string().url() })).default([]),
  }),
});

export type Sitio = z.infer<typeof EsquemaSitio>;
export type SeccionSitio = z.infer<typeof Seccion>;
export type AccionSitio = z.infer<typeof Accion>;
