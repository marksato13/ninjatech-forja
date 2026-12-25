import { Estado } from "@forja/panel/componentes/Estado";
import { Filtro } from "@forja/panel/componentes/Filtro";
import { numeroDePagina, Paginas } from "@forja/panel/componentes/Paginas";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { dia, diaCivil } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { importeDe, oportunidades, resumen } from "@/lib/datos";
import { elegida, VISTAS } from "@/lib/vistas";

export const metadata: Metadata = { title: "Oportunidades" };

const ESTADOS = [
  { valor: "abierta", texto: "Abiertas" },
  { valor: "ganada", texto: "Ganadas" },
  { valor: "perdida", texto: "Perdidas" },
];

export default async function Oportunidades({ searchParams }: PageProps<"/oportunidades">) {
  const busqueda = await searchParams;
  const estado = elegida(busqueda.estado, ESTADOS, "abierta");
  const ver = elegida(busqueda.ver, VISTAS, "todas");
  const pagina = numeroDePagina(busqueda.pagina);
  const [r, { filas, hay_mas }] = await Promise.all([resumen(), oportunidades(estado, ver, pagina)]);
  const enlace = (cambio: Record<string, string>) => `/oportunidades?${new URLSearchParams({ estado, ver, ...cambio })}`;
  const abiertas = estado === "abierta";
  return (
    <>
      <header className="titulo">
        <h1>Oportunidades</h1>
        <Filtro nombre="Estado" opciones={ESTADOS.map((e) => ({ ...e, href: enlace({ estado: e.valor }) }))} actual={estado} />
        <Filtro nombre="Quién la lleva" opciones={VISTAS.map((v) => ({ ...v, href: enlace({ ver: v.valor }) }))} actual={ver} />
      </header>
      <section aria-label="Lista de oportunidades">
        <Tabla
          titulo="Oportunidades"
          columnas={["Oportunidad", "Contacto", "Responsable", abiertas ? "Etapa" : "Cerrada", abiertas ? "Próxima tarea" : "Resultado", "Importe"]}
          cifras={[5]}
          filas={filas.map((o) => ({
            id: o.id,
            celdas: [
              <Link key="t" href={`/oportunidades/${o.id}`}>
                {o.titulo}
              </Link>,
              o.empresa ? `${o.contacto}, ${o.empresa}` : o.contacto,
              o.responsable ?? "Nadie todavía",
              abiertas ? (
                <span key="e" className="junto">
                  {r.etapa(o.etapa)} {o.detenida && <Estado tono="aviso">{o.dias_en_etapa} días</Estado>}
                </span>
              ) : (
                o.cerrada_en && dia(o.cerrada_en)
              ),
              abiertas ? (
                o.proxima && (
                  <span key="p" className="junto">
                    {o.proxima.titulo}, {diaCivil(o.proxima.vence_el)} {o.proxima.vencida && <Estado tono="riesgo">Vencida</Estado>}
                  </span>
                )
              ) : (
                <Estado key="r" tono={o.estado === "ganada" ? "correcto" : "riesgo"}>
                  {o.estado === "ganada" ? "Ganada" : "Perdida"}
                </Estado>
              ),
              importeDe(o),
            ],
          }))}
          vacio={
            <>
              <p>No hay oportunidades en esta vista.</p>
              <p>Una oportunidad se abre desde la ficha de su contacto.</p>
              <Link href="/contactos">Ver contactos</Link>
            </>
          }
        />
        <Paginas pagina={pagina} hayMas={hay_mas} enlace={(n) => enlace({ pagina: String(n) })} />
      </section>
    </>
  );
}
