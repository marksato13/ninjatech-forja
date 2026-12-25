/**
 * Los tokens viven en cookies que el JavaScript del navegador no puede leer.
 * El prefijo `__Host-` obliga a `Secure`, a `Path=/` y a no compartirlas con subdominios.
 */
export const COOKIE = {
  acceso: "__Host-acceso",
  refresco: "__Host-refresco",
  empresa: "__Host-empresa",
  /** Clave correcta, falta el código. Dura lo que el token de preautenticación. */
  paso: "__Host-paso",
} as const;

export const OPCIONES = { httpOnly: true, secure: true, sameSite: "lax", path: "/" } as const;

export const SEGUNDOS_DEL_PASO = 5 * 60;

/** Se renueva un poco antes de vencer, para no mandar un token a punto de morir. */
export const vidaDelAcceso = (segundos: number) => Math.max(segundos - 30, 1);
