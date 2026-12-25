/**
 * Se entra con la cuenta de la empresa y no hay claves propias. Lo fija `env` en next.config:
 * queda escrito al construir, también en lo que corre en el navegador.
 */
export const ENTRADA_UNICA = process.env.ENTRADA_UNICA === "si";

/** Dirección interna de la API. No llega nunca al navegador. */
export function urlDeLaApi(ruta: string): string {
  const base = process.env.API_URL;
  if (!base) throw new Error("Falta la variable API_URL, la dirección interna del servicio");
  return base.replace(/\/$/, "") + ruta;
}
