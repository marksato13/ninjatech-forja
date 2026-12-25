"use client";

import { Estado } from "@forja/panel/componentes/Estado";
import { dinero } from "@forja/panel/formato";
import Link from "next/link";
import { startTransition, useOptimistic, useState } from "react";
import { soltarOportunidad } from "@/lib/acciones";
import type { Columna, Oportunidad } from "@/lib/datos";

type Props = { columnas: Columna[]; etapas: { clave: string; nombre: string }[]; abierta?: string; enlace: string };
type Movimiento = { id: string; desde: string; hasta: string };

function mover(columnas: Columna[], { id, desde, hasta }: Movimiento): Columna[] {
  const fila = columnas.find((c) => c.etapa === desde)?.filas.find((f) => f.id === id);
  if (!fila) return columnas;
  return columnas.map((c) => {
    if (c.etapa === desde) return { ...c, cuantas: c.cuantas - 1, filas: c.filas.filter((f) => f.id !== id) };
    if (c.etapa === hasta) return { ...c, cuantas: c.cuantas + 1, filas: [...c.filas, { ...fila, etapa: hasta, dias_en_etapa: 0, detenida: false }] };
    return c;
  });
}

/**
 * El embudo. Arrastrar es un atajo para el ratón: con teclado o con el dedo se abre la
 * ficha y se elige la etapa ahí.
 */
export function Tablero({ columnas, etapas, abierta, enlace }: Props) {
  const [vista, adelantar] = useOptimistic(columnas, mover);
  const [arrastrada, setArrastrada] = useState<Pick<Movimiento, "id" | "desde"> | null>(null);
  const [encima, setEncima] = useState<string | null>(null);
  const [aviso, setAviso] = useState<{ error?: string; hecho?: string }>({});
  const nombre = (clave: string) => etapas.find((e) => e.clave === clave)?.nombre ?? clave;

  function soltar(hasta: string) {
    setEncima(null);
    if (!arrastrada || arrastrada.desde === hasta) return;
    const movimiento = { ...arrastrada, hasta };
    setAviso({});
    startTransition(async () => {
      adelantar(movimiento);
      const error = await soltarOportunidad(movimiento).catch(() => "No se pudo mover. Revise su conexión y vuelva a intentarlo.");
      startTransition(() => setAviso(error ? { error } : { hecho: `Movida a «${nombre(hasta)}».` }));
    });
  }

  return (
    <div className="embudo">
      <p role="status" className="respuesta">
        {aviso.hecho}
      </p>
      {aviso.error && (
        <p role="alert" className="error">
          {aviso.error}
        </p>
      )}
      <div className="tablero" role="region" aria-label="Embudo" tabIndex={0}>
        {vista.map((c) => (
          <section
            key={c.etapa}
            className="columna"
            aria-labelledby={`etapa-${c.etapa}`}
            data-encima={(encima === c.etapa && arrastrada?.desde !== c.etapa) || undefined}
            onDragOver={(e) => {
              if (!arrastrada) return;
              e.preventDefault();
              setEncima(c.etapa);
            }}
            onDragLeave={(e) => {
              if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setEncima(null);
            }}
            onDrop={(e) => {
              e.preventDefault();
              soltar(c.etapa);
            }}
          >
            <header>
              <h2 id={`etapa-${c.etapa}`}>
                {nombre(c.etapa)} <span className="nota">{c.cuantas}</span>
              </h2>
              <p className="nota cifras">{c.totales.map((t) => dinero(t.importe, t.moneda)).join(" y ") || "Sin importes"}</p>
            </header>
            {c.filas.length === 0 ? (
              <p className="nota">Nada en esta etapa.</p>
            ) : (
              <ul>
                {c.filas.map((o) => (
                  <Tarjeta
                    key={o.id}
                    o={o}
                    href={`${enlace}&abierta=${o.id}`}
                    abierta={o.id === abierta}
                    alTomar={() => setArrastrada({ id: o.id, desde: c.etapa })}
                    alDejar={() => {
                      setArrastrada(null);
                      setEncima(null);
                    }}
                  />
                ))}
              </ul>
            )}
            {c.cuantas > c.filas.length && (
              <p className="nota">
                Se muestran {c.filas.length} de {c.cuantas}. <Link href="/oportunidades">Ver la lista completa</Link>
              </p>
            )}
          </section>
        ))}
      </div>
    </div>
  );
}

type PropsDeTarjeta = { o: Oportunidad; href: string; abierta: boolean; alTomar: () => void; alDejar: () => void };

function Tarjeta({ o, href, abierta, alTomar, alDejar }: PropsDeTarjeta) {
  return (
    <li
      className="tarjeta"
      data-abierta={abierta || undefined}
      draggable
      onDragStart={(e) => {
        e.dataTransfer.effectAllowed = "move";
        e.dataTransfer.setData("text/plain", o.titulo);
        alTomar();
      }}
      onDragEnd={alDejar}
    >
      <Link id={`tarjeta-${o.id}`} href={href} scroll={false} draggable={false} aria-current={abierta || undefined}>
        {o.titulo}
      </Link>
      <p>{o.empresa ?? o.contacto}</p>
      <p className="cifras">{o.importe ? dinero(o.importe, o.moneda) : "Sin importe"}</p>
      <p className="nota">{o.responsable ?? "Sin responsable"}</p>
      {o.proxima?.vencida ? (
        <Estado tono="riesgo">Tarea vencida</Estado>
      ) : (
        o.detenida && <Estado tono="aviso">{o.dias_en_etapa} días sin avanzar</Estado>
      )}
    </li>
  );
}
