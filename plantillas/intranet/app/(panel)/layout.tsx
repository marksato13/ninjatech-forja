import { Panel } from "@forja/panel/componentes/Panel";
import { PaginaSinAcceso } from "@forja/panel/paginas/sin-acceso";
import { sesionActual } from "@forja/panel/sesion";
import { sitio } from "@/contenido/cargar";
import { resumen } from "@/lib/datos";

const ENLACES = [
  { href: "/", texto: "Inicio" },
  { href: "/tramites", texto: "Trámites" },
  { href: "/documentos", texto: "Documentos" },
  { href: "/comunicados", texto: "Comunicados" },
  { href: "/personas", texto: "Personas" },
  { href: "/buscar", texto: "Buscar" },
  { href: "/cuenta", texto: "Su cuenta" },
];

export default async function EstructuraDeLaIntranet({ children }: { children: React.ReactNode }) {
  const yo = await sesionActual();
  if (!yo.empresa) return <PaginaSinAcceso soporte={sitio.soporte} />;
  const { area } = await resumen();
  return (
    <Panel empresa={yo.empresa.razon_social} detalle={area} persona={yo.nombre} enlaces={ENLACES}>
      {children}
    </Panel>
  );
}
