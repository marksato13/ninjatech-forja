export const VISTAS = [
  { valor: "mias", texto: "Mías" },
  { valor: "sin_responsable", texto: "Sin responsable" },
  { valor: "todas", texto: "Todas" },
];

/** Lee un filtro de la dirección sin fiarse de lo que traiga. */
export const elegida = <T extends string>(valor: string | string[] | undefined, opciones: readonly { valor: T }[], otra: T): T =>
  opciones.find((o) => o.valor === valor)?.valor ?? otra;
