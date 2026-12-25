/** Fondo de cada diseño. Debe coincidir con --fondo en estilos/<diseño>.css: lo comprueba la prueba. */
export const FONDOS = {
  carta: "#eff4f1",
  consulta: "#e3edf4",
  ficha: "#ffffff",
  corte: "#e4e6e4",
  lamina: "#fbfbfd",
  indice: "#ecc94b",
} as const;

export type Diseno = keyof typeof FONDOS;
export const DISENOS = Object.keys(FONDOS) as [Diseno, ...Diseno[]];

function luminancia(color: string): number {
  const canal = (desde: number) => {
    const v = Number.parseInt(color.slice(desde, desde + 2), 16) / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * canal(1) + 0.7152 * canal(3) + 0.0722 * canal(5);
}

/** Razón de contraste de WCAG 2.2, de 1 a 21. */
export function contraste(a: string, b: string): number {
  const [la, lb] = [luminancia(a), luminancia(b)];
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}
