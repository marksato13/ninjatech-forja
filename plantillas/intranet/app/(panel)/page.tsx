import { Estado } from "@forja/panel/componentes/Estado";
import { cuenta, dia, diaCivil } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { Buscador } from "@forja/panel/componentes/Buscador";
import { comunicados, documentos, resumen, tramites } from "@/lib/datos";

export const metadata: Metadata = { title: "Inicio" };

const POR_RAMA = 5;

export default async function Inicio() {
  const [r, porDecidir, avisos] = await Promise.all([resumen(), tramites("por_decidir"), comunicados()]);
  const porAprobar = r.documentos_por_aprobar > 0 ? (await documentos("por_aprobar")).filas : [];
  const pendiente = [
    r.tramites_por_decidir > 0 && cuenta(r.tramites_por_decidir, "trámite espera su decisión", "trámites esperan su decisión"),
    r.comunicados_por_confirmar > 0 && cuenta(r.comunicados_por_confirmar, "comunicado por confirmar", "comunicados por confirmar"),
    r.documentos_por_aprobar > 0 && cuenta(r.documentos_por_aprobar, "documento por aprobar", "documentos por aprobar"),
  ].filter((p) => p !== false);

  return (
    <>
      <header className="titulo">
        <div>
          <h1>{pendiente[0] ?? "No tiene nada pendiente"}</h1>
          {pendiente.length > 1 && <p>También tiene {pendiente.slice(1).join(" y ")}.</p>}
        </div>
        <Link className="boton" data-enfasis="principal" href="/tramites/nuevo">
          Pedir un trámite
        </Link>
      </header>

      <Buscador ruta="/buscar" etiqueta="Buscar personas, documentos o comunicados" obligatorio />

      {porDecidir.filas.length > 0 && (
        <section aria-labelledby="decidir">
          <h2 id="decidir">Trámites por decidir</h2>
          <ul className="ramas">
            {porDecidir.filas.slice(0, POR_RAMA).map((t) => (
              <li key={t.id}>
                <Link href={`/tramites/${t.id}`}>{t.asunto}</Link>
                <p>
                  {t.vencido && <Estado tono="riesgo">Sin respuesta a tiempo</Estado>}
                  <span>{t.nombre_flujo}</span>
                  <span>{t.solicitante}</span>
                  {t.vence_el && <span>Para el {diaCivil(t.vence_el)}</span>}
                </p>
              </li>
            ))}
          </ul>
          <Link href="/tramites?ver=por_decidir">Ver los trámites por decidir</Link>
        </section>
      )}

      {porAprobar.length > 0 && (
        <section aria-labelledby="aprobar">
          <h2 id="aprobar">Documentos por aprobar</h2>
          <ul className="ramas">
            {porAprobar.slice(0, POR_RAMA).map((d) => (
              <li key={d.id}>
                <Link href={`/documentos/${d.id}`}>{d.titulo}</Link>
                <p>
                  <span>Versión {d.pendiente}</span>
                  <span>{d.vigente ? `Reemplaza a la ${d.vigente}` : "Es la primera"}</span>
                </p>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section aria-labelledby="comunicados">
        <h2 id="comunicados">Comunicados</h2>
        {avisos.filas.length > 0 ? (
          <ul className="ramas">
            {avisos.filas.slice(0, POR_RAMA).map((c) => (
              <li key={c.id}>
                <Link href={`/comunicados/${c.id}`}>{c.titulo}</Link>
                <p>
                  {c.por_confirmar && <Estado tono="aviso">Por confirmar</Estado>}
                  <span>{c.area ? `Para ${c.area}` : "Para toda la empresa"}</span>
                  <span>{dia(c.publicado_en)}</span>
                </p>
              </li>
            ))}
          </ul>
        ) : (
          <p>Todavía no hay comunicados.</p>
        )}
        <Link href="/comunicados">Ver los comunicados</Link>
      </section>
    </>
  );
}
