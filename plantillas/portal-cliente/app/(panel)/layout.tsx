import { Panel } from "@forja/panel/componentes/Panel";
import { PaginaSinAcceso } from "@forja/panel/paginas/sin-acceso";
import { sesionActual } from "@forja/panel/sesion";
import { sitio } from "@/contenido/cargar";
import { resumen } from "@/lib/datos";

export default async function EstructuraDelPortal({ children }: { children: React.ReactNode }) {
  const yo = await sesionActual();
  if (!yo.empresa) return <PaginaSinAcceso soporte={sitio.soporte} />;
  const r = await resumen();
  const enlaces = [
    { href: "/", texto: "Inicio" },
    { href: "/solicitudes", texto: "Solicitudes" },
    { href: "/documentos", texto: "Documentos" },
    { href: "/pagos", texto: "Pagos" },
    ...(r.vista === "equipo" ? [{ href: "/clientes", texto: "Clientes" }] : []),
    ...(r.permisos.includes("miembro:leer") ? [{ href: "/equipo", texto: "Equipo" }] : []),
    { href: "/cuenta", texto: "Su cuenta" },
  ];
  return (
    <Panel empresa={yo.empresa.razon_social} detalle={r.cliente} persona={yo.nombre} enlaces={enlaces}>
      {children}
    </Panel>
  );
}
