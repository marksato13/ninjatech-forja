"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

export type Enlace = { href: string; texto: string };

export function Navegacion({ enlaces, children }: { enlaces: Enlace[]; children: React.ReactNode }) {
  const ruta = usePathname();
  // Se guarda en qué ruta se abrió: al navegar deja de coincidir y el menú se cierra solo.
  const [abiertoEn, setAbiertoEn] = useState<string | null>(null);
  const abierto = abiertoEn === ruta;
  const activo = (href: string) => (href === "/" ? ruta === "/" : ruta === href || ruta.startsWith(`${href}/`));

  return (
    <div
      className="menu"
      data-abierto={abierto || undefined}
      onKeyDown={(e) => {
        if (e.key !== "Escape" || !abierto) return;
        setAbiertoEn(null);
        e.currentTarget.querySelector("button")?.focus();
      }}
    >
      <button type="button" className="boton" aria-expanded={abierto} aria-controls="menu" onClick={() => setAbiertoEn(abierto ? null : ruta)}>
        Menú
      </button>
      <div id="menu" className="menu-contenido">
        <nav aria-label="Principal">
          <ul>
            {enlaces.map((e) => (
              <li key={e.href}>
                <Link href={e.href} aria-current={activo(e.href) ? "page" : undefined}>
                  {e.texto}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        {children}
      </div>
    </div>
  );
}
