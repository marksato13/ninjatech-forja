/** Dirección interna de la API. No llega nunca al navegador. */
export function urlDeLaApi(ruta: string): string {
  const base = process.env.API_URL;
  if (!base) throw new Error("Falta la variable API_URL, la dirección interna del servicio");
  return base.replace(/\/$/, "") + ruta;
}
