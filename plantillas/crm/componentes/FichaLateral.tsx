"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef } from "react";

type Props = { id: string; titulo: string; cerrar: string; children: React.ReactNode };

/** La ficha al lado del embudo. Al abrirla recibe el foco; al cerrarla vuelve a su tarjeta. */
export function FichaLateral({ id, titulo, cerrar, children }: Props) {
  const router = useRouter();
  const encabezado = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    encabezado.current?.focus();
    return () => {
      // Tras pintar: si se cerró y no se abrió otra, el foco se quedó sin dueño.
      setTimeout(() => {
        if (document.activeElement === document.body) document.getElementById(`tarjeta-${id}`)?.focus();
      });
    };
  }, [id]);

  return (
    <aside
      className="ficha-lateral"
      aria-labelledby="ficha-titulo"
      onKeyDown={(e) => {
        // Escape dentro de un campo es del campo: no debe perder lo escrito.
        if (e.key === "Escape" && !(e.target as HTMLElement).closest("input, textarea, select")) router.push(cerrar, { scroll: false });
      }}
    >
      <header className="titulo">
        <h2 id="ficha-titulo" ref={encabezado} tabIndex={-1}>
          {titulo}
        </h2>
        <div className="acciones">
          <Link className="boton" href={cerrar} scroll={false}>
            Cerrar ficha
          </Link>
          <Link className="boton" href={`/oportunidades/${id}`}>
            Ver ficha completa
          </Link>
        </div>
      </header>
      {children}
    </aside>
  );
}
