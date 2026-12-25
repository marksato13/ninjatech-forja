import Link from "next/link";

/** Anterior y siguiente. No aparece si todo cabe en una página. */
export function Paginas({ pagina, hayMas, enlace }: { pagina: number; hayMas: boolean; enlace: (n: number) => string }) {
  if (pagina === 1 && !hayMas) return null;
  return (
    <nav className="paginas" aria-label="Páginas de la lista">
      {pagina > 1 && <Link href={enlace(pagina - 1)}>Página anterior</Link>}
      <span>Página {pagina}</span>
      {hayMas && <Link href={enlace(pagina + 1)}>Página siguiente</Link>}
    </nav>
  );
}

/** Lee `?pagina=` sin fiarse de lo que traiga. */
export function numeroDePagina(valor: string | string[] | undefined): number {
  const n = Number(valor);
  return Number.isInteger(n) && n >= 1 && n <= 10_000 ? n : 1;
}
