/** Colores que un cliente puede cambiar. Los que falten quedan con el valor por defecto. */
export type ColoresDeMarca = { acento?: string | undefined; tinta?: string | undefined };

/** Debe coincidir con --color-fondo de tokens.css. Lo comprueba la prueba. */
export const FONDO = "#f6f7f9";

const MINIMO_ACENTO = 4.5;
/** Más alto que el 4,5 de WCAG AA porque de la tinta sale también el texto suave. */
const MINIMO_TINTA = 10;
const PARTE_DE_TINTA_EN_SUAVE = 0.75;

export const HEXADECIMAL = /^#[0-9a-f]{6}$/i;

function canales(color: string): [number, number, number] {
  if (!HEXADECIMAL.test(color)) throw new Error(`Color no válido: ${color}. Usa el formato #rrggbb.`);
  const leer = (desde: number) => Number.parseInt(color.slice(desde, desde + 2), 16);
  return [leer(1), leer(3), leer(5)];
}

function luminancia(color: string): number {
  const [r, g, b] = canales(color).map((canal) => {
    const v = canal / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** Razón de contraste de WCAG 2.2, de 1 a 21. */
export function contraste(a: string, b: string): number {
  const [la, lb] = [luminancia(a), luminancia(b)];
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

function mezclar(color: string, con: string, parte: number): string {
  const [a, b] = [canales(color), canales(con)];
  const mezcla = a.map((canal, i) => Math.round(canal * parte + (b[i] ?? 0) * (1 - parte)));
  return `#${mezcla.map((canal) => canal.toString(16).padStart(2, "0")).join("")}`;
}

/** Qué colores no se pueden leer bien. Lista vacía si la marca es válida. */
export function problemasDeMarca({ acento, tinta }: ColoresDeMarca): string[] {
  const revisar = (nombre: string, color: string | undefined, minimo: number) => {
    if (color === undefined) return [];
    const razon = contraste(color, FONDO);
    if (razon >= minimo) return [];
    // Se trunca: redondear 4,46 a 4,5 haría parecer que cumple.
    const medida = (Math.floor(razon * 100) / 100).toFixed(2);
    return [`${nombre} ${color} tiene un contraste de ${medida}:1 sobre el fondo y necesita ${minimo}:1. Usa un tono más oscuro.`];
  };
  return [...revisar("El acento", acento, MINIMO_ACENTO), ...revisar("La tinta", tinta, MINIMO_TINTA)];
}

/** Variables CSS que sustituyen a las de tokens.css. Va en el `style` del elemento html. */
export function variablesDeMarca({ acento, tinta }: ColoresDeMarca): Record<`--${string}`, string> {
  return {
    ...(acento && { "--color-acento": acento }),
    ...(tinta && {
      "--color-tinta": tinta,
      "--color-tinta-suave": mezclar(tinta, FONDO, PARTE_DE_TINTA_EN_SUAVE),
    }),
  };
}
