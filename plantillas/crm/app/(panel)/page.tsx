import { Estado } from "@forja/panel/componentes/Estado";
import { numeroDePagina, Paginas } from "@forja/panel/componentes/Paginas";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { cuenta, diaCivil } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { Hecha } from "@/componentes/Seguimiento";
import { Telefono } from "@/componentes/Telefono";
import { ESTADO_DE_TAREA, resumen, tareas } from "@/lib/datos";

export const metadata: Metadata = { title: "Inicio" };

export default async function Inicio({ searchParams }: PageProps<"/">) {
  const pagina = numeroDePagina((await searchParams).pagina);
  const [r, { filas, hay_mas }] = await Promise.all([resumen(), tareas({ ver: "mias", pagina })]);
  const avisos = [
    r.sin_responsable > 0 && {
      href: "/embudo?ver=sin_responsable",
      texto: cuenta(r.sin_responsable, "interesado espera", "interesados esperan"),
      detalle: "Sin responsable todavía",
    },
    r.detenidas > 0 && {
      href: "/embudo?ver=mias",
      texto: cuenta(r.detenidas, "oportunidad suya sin avanzar", "oportunidades suyas sin avanzar"),
      detalle: "Llevan en su etapa más días de lo previsto",
    },
    r.envios_fallidos > 0 && {
      href: "/correos?ver=fallidos",
      texto: cuenta(r.envios_fallidos, "envío no salió", "envíos no salieron"),
      detalle: "Falta reintentar o descartar",
    },
  ].filter((a) => a !== false);
  return (
    <>
      <header className="titulo">
        <h1>Lo que toca hoy</h1>
        <Link className="boton" data-enfasis="principal" href="/contactos/nuevo">
          Registrar contacto
        </Link>
      </header>
      {avisos.length > 0 && (
        <section aria-label="Requiere atención">
          <ul className="ramas">
            {avisos.map((a) => (
              <li key={a.href}>
                <p>
                  <Link href={a.href}>{a.texto}</Link>
                  <span>{a.detalle}</span>
                </p>
              </li>
            ))}
          </ul>
        </section>
      )}
      <section>
        <h2>Sus tareas</h2>
        <Tabla
          titulo="Sus tareas"
          columnas={["Tarea", "Contacto", "Teléfono", "Vence", ""]}
          filas={filas.map((t) => ({
            id: t.id,
            celdas: [
              <Link key="t" href={t.oportunidad_id ? `/oportunidades/${t.oportunidad_id}` : `/contactos/${t.contacto_id}`}>
                {t.titulo}
              </Link>,
              t.contacto,
              t.telefono && <Telefono key="w" numero={t.telefono} />,
              <span key="v" className="junto">
                {diaCivil(t.vence_el)} {t.cuando !== "despues" && <Estado tono={ESTADO_DE_TAREA[t.cuando].tono}>{ESTADO_DE_TAREA[t.cuando].texto}</Estado>}
              </span>,
              <Hecha key="h" tarea={t} />,
            ],
          }))}
          vacio={
            <>
              <p>No tiene tareas pendientes.</p>
              <Link href="/embudo">Ver su embudo</Link>
            </>
          }
        />
        <Paginas pagina={pagina} hayMas={hay_mas} enlace={(n) => `/?pagina=${n}`} />
      </section>
    </>
  );
}
