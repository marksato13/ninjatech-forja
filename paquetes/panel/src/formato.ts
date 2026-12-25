const ZONA = "America/Lima";
const fecha = new Intl.DateTimeFormat("es-PE", { timeZone: ZONA, day: "numeric", month: "short", year: "numeric" });
const fechaHora = new Intl.DateTimeFormat("es-PE", {
  timeZone: ZONA,
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

/** Espacios que no se parten: una fecha o un tamaño no quedan en dos líneas. */
const unido = (texto: string) => texto.replaceAll(" ", "\u00a0");

/** Un instante, como día en Perú. */
export const dia = (iso: string) => unido(fecha.format(new Date(iso)));

/** Un día sin hora (`2026-12-31`). A mediodía en Perú para que no salte al anterior. */
export const diaCivil = (iso: string) => unido(fecha.format(new Date(`${iso}T12:00:00-05:00`)));

export const momento = (iso: string) => fechaHora.format(new Date(iso));

/** El importe llega como texto y no pasa por `Number`: así no pierde céntimos. */
export const dinero = (importe: string, moneda: string) =>
  new Intl.NumberFormat("es-PE", { style: "currency", currency: moneda }).format(importe as `${number}`);

export function tamano(bytes: number): string {
  const [valor, unidad] = bytes < 1024 ** 2 ? [Math.max(bytes / 1024, 1), "KB"] : [bytes / 1024 ** 2, "MB"];
  return `${valor.toLocaleString("es-PE", { maximumFractionDigits: unidad === "KB" ? 0 : 1 })}\u00a0${unidad}`;
}

/** `2 solicitudes`, `1 solicitud`. */
export const cuenta = (n: number, uno: string, varios: string) => `${n} ${n === 1 ? uno : varios}`;
