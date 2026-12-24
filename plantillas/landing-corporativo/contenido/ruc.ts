const PESOS = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2];

/** RUC peruano: 11 dígitos, prefijo de tipo de contribuyente y dígito verificador (módulo 11). */
export function rucValido(ruc: string): boolean {
  if (!/^(10|15|16|17|20)\d{9}$/.test(ruc)) return false;
  const suma = PESOS.reduce((total, peso, i) => total + Number(ruc[i]) * peso, 0);
  // El resto 1 da 10, que se escribe 0. El resto 0 da 11, que se escribe 1.
  return (11 - (suma % 11)) % 10 === Number(ruc[10]);
}
