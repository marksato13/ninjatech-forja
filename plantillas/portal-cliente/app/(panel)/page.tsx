import { Estado } from "@forja/panel/componentes/Estado";
import { cuenta, dia, diaCivil, dinero } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { cobros, ESTADO_DE_COBRO, estadoDeSolicitud, resumen, solicitudes } from "@/lib/datos";

export const metadata: Metadata = { title: "Inicio" };

const POR_RAMA = 5;

export default async function Inicio() {
  const [r, abiertas, pendientes] = await Promise.all([resumen(), solicitudes("abiertas"), cobros("pendientes")]);
  const esCliente = r.vista === "cliente";
  const esperan = abiertas.filas.filter((s) => (esCliente ? s.estado === "esperando_cliente" : s.estado !== "esperando_cliente"));
  const vencido = r.por_pagar.filter((p) => Number(p.vencido) > 0);
  const n = r.esperan_respuesta;

  return (
    <>
      <header className="titulo">
        <h1>
          {n > 0
            ? `${cuenta(n, "solicitud espera", "solicitudes esperan")} ${esCliente ? "su respuesta" : "al equipo"}`
            : vencido.length > 0
              ? "Hay pagos vencidos"
              : "No hay nada pendiente de su parte"}
        </h1>
        {esCliente && (
          <Link className="boton" data-enfasis="principal" href="/solicitudes/nueva">
            Pedir ayuda
          </Link>
        )}
      </header>

      <section aria-labelledby="solicitudes">
        <h2 id="solicitudes">{esCliente ? "Le toca responder" : "Por atender"}</h2>
        {esperan.length > 0 ? (
          <ul className="ramas">
            {esperan.slice(0, POR_RAMA).map((s) => {
              const estado = estadoDeSolicitud(s.estado, r.vista);
              return (
                <li key={s.id}>
                  <Link href={`/solicitudes/${s.id}`}>{s.asunto}</Link>
                  <p>
                    <Estado tono={estado.tono}>{estado.texto}</Estado>
                    {!esCliente && <span>{s.cliente}</span>}
                    <span>{dia(s.actualizada_en)}</span>
                  </p>
                </li>
              );
            })}
          </ul>
        ) : (
          <p>
            {r.abiertas > 0
              ? `${cuenta(r.abiertas, "solicitud sigue abierta", "solicitudes siguen abiertas")}, sin nada pendiente aquí.`
              : "No hay solicitudes abiertas."}
          </p>
        )}
        <Link href="/solicitudes">Ver las solicitudes</Link>
      </section>

      <section aria-labelledby="pagos">
        <h2 id="pagos">Por pagar</h2>
        {r.por_pagar.length > 0 && (
          <dl className="totales">
            {r.por_pagar.map((p) => (
              <div key={p.moneda}>
                <dt>{p.moneda === "PEN" ? "En soles" : "En dólares"}</dt>
                <dd>{dinero(p.total, p.moneda)}</dd>
                {Number(p.vencido) > 0 && (
                  <dd>
                    <Estado tono="riesgo">{dinero(p.vencido, p.moneda)} vencido</Estado>
                  </dd>
                )}
              </div>
            ))}
          </dl>
        )}
        {pendientes.filas.length > 0 ? (
          <ul className="ramas">
            {pendientes.filas.slice(0, POR_RAMA).map((c) => (
              <li key={c.id}>
                <span>
                  {c.concepto}, {dinero(c.importe, c.moneda)}
                </span>
                <p>
                  <Estado tono={ESTADO_DE_COBRO[c.estado].tono}>{ESTADO_DE_COBRO[c.estado].texto}</Estado>
                  {!esCliente && <span>{c.cliente}</span>}
                  <span>
                    {c.estado === "vencido" ? "Venció" : "Vence"} el {diaCivil(c.vence_el)}
                  </span>
                </p>
              </li>
            ))}
          </ul>
        ) : (
          <p>No hay pagos pendientes.</p>
        )}
        <Link href="/pagos">Ver los pagos</Link>
      </section>
    </>
  );
}
