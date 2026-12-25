import Link from "next/link";

/** Vistas de una misma lista. Son enlaces: se pueden guardar, compartir y deshacer con Atrás. */
export function Filtro({ nombre, opciones, actual }: { nombre: string; opciones: { valor: string; texto: string; href: string }[]; actual: string }) {
  return (
    <nav className="filtro" aria-label={nombre}>
      {opciones.map((o) => (
        <Link key={o.valor} href={o.href} aria-current={o.valor === actual ? "true" : undefined}>
          {o.texto}
        </Link>
      ))}
    </nav>
  );
}
