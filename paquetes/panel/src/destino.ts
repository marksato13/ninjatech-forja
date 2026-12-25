/** Página interna a la que volver después de entrar. Nunca otro sitio. */
export function destinoSeguro(valor: unknown): string {
  if (typeof valor !== "string" || !/^\/(?![/\\])[^\\\s]*$/.test(valor)) return "/";
  return valor.startsWith("/entrar") || valor.startsWith("/activar") ? "/" : valor;
}
