import { Panel } from "@forja/panel/componentes/Panel";
import { PaginaSinAcceso } from "@forja/panel/paginas/sin-acceso";
import { sesionActual } from "@forja/panel/sesion";
import { AlDia } from "@/componentes/AlDia";
import { sitio } from "@/contenido/cargar";
import { resumen } from "@/lib/datos";

export default async function EstructuraDelCrm({ children }: { children: React.ReactNode }) {
  const yo = await sesionActual();
  if (!yo.empresa) return <PaginaSinAcceso soporte={sitio.soporte} />;
  const r = await resumen();
  const enlaces = [
    { href: "/", texto: "Inicio" },
    { href: "/embudo", texto: "Embudo" },
    { href: "/oportunidades", texto: "Oportunidades" },
    { href: "/contactos", texto: "Contactos" },
    { href: "/correos", texto: "Envíos" },
    ...(r.puede("captacion:gestionar") ? [{ href: "/captacion", texto: "Entradas" }] : []),
    ...(yo.empresa.rol === "admin" ? [{ href: "/equipo", texto: "Equipo" }] : []),
    { href: "/cuenta", texto: "Su cuenta" },
  ];
  return (
    <Panel empresa={yo.empresa.razon_social} persona={yo.nombre} enlaces={enlaces}>
      <AlDia />
      {children}
    </Panel>
  );
}
