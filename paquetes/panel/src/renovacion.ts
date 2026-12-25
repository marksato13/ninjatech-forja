/**
 * Renovación de la sesión.
 *
 * El token de refresco es de un solo uso: si llega dos veces, el núcleo entiende que
 * alguien lo copió y cierra la sesión. Un navegador lanza varias peticiones a la vez,
 * así que todas las que traen el mismo token deben compartir una sola renovación.
 *
 * La memoria es de este proceso. Con varias réplicas de la web hace falta afinidad de
 * sesión en el balanceador, o mover este registro a Redis.
 */

export type Tokens = { acceso: string; refresco: string; segundos: number };

/** `rechazada`: la sesión terminó. `sin-servicio`: no se sabe, y no hay que cerrarla. */
export type Resultado = Tokens | "rechazada" | "sin-servicio";

/** Cubre a las peticiones que salieron con la cookie anterior y llegan un poco después. */
const GRACIA_MS = 30_000;

export function crearRenovador(pedir: (refresco: string) => Promise<Resultado>, gracia = GRACIA_MS) {
  const enCurso = new Map<string, Promise<Resultado>>();
  return (refresco: string): Promise<Resultado> => {
    const previa = enCurso.get(refresco);
    if (previa) return previa;
    const nueva = pedir(refresco).catch((): Resultado => "sin-servicio");
    enCurso.set(refresco, nueva);
    void nueva.then((resultado) => {
      // Un fallo de red no gastó el token: se puede reintentar enseguida.
      if (resultado === "sin-servicio") enCurso.delete(refresco);
      else setTimeout(() => enCurso.delete(refresco), gracia).unref();
    });
    return nueva;
  };
}
