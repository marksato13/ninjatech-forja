import { Estado } from "@forja/panel/componentes/Estado";
import { Formulario } from "@forja/panel/componentes/Formulario";
import { Tabla } from "@forja/panel/componentes/Tabla";
import type { Metadata } from "next";
import Link from "next/link";
import { DatosDeContacto } from "@/componentes/DatosDeContacto";
import { DatosDeVenta } from "@/componentes/DatosDeVenta";
import { Historia } from "@/componentes/Historia";
import { Seguimiento, TareasPendientes } from "@/componentes/Seguimiento";
import { Telefono } from "@/componentes/Telefono";
import { cambiarContacto, cambiarPreferencia, crearOportunidad } from "@/lib/acciones";
import { contacto, importeDe, resumen, tareas } from "@/lib/datos";

type Props = PageProps<"/contactos/[id]">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await contacto((await params).id)).nombre };
}

export default async function PaginaDeContacto({ params }: Props) {
  const { id } = await params;
  const [r, c, pendientes] = await Promise.all([resumen(), contacto(id), tareas({ ver: "todas", contacto_id: id })]);
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/contactos">Contactos</Link>
          <h1>{c.nombre}</h1>
          {c.empresa && <p>{c.empresa}</p>}
        </div>
      </header>
      <div className="ficha-entera">
        <dl className="datos">
          {c.correo && (
            <>
              <dt>Correo</dt>
              <dd className="junto">
                {c.correo} {c.no_escribir && <Estado tono="riesgo">No quiere correos</Estado>}
              </dd>
            </>
          )}
          {c.telefono && (
            <>
              <dt>Teléfono</dt>
              <dd>
                <Telefono numero={c.telefono} />
              </dd>
            </>
          )}
          <dt>Llegó por</dt>
          <dd>{c.origen}</dd>
        </dl>
        <section>
          <h2>Oportunidades</h2>
          <Tabla
            titulo={`Oportunidades de ${c.nombre}`}
            columnas={["Oportunidad", "Estado", "Importe"]}
            cifras={[2]}
            filas={c.oportunidades.map((o) => ({
              id: o.id,
              celdas: [
                <Link key="t" href={`/oportunidades/${o.id}`}>
                  {o.titulo}
                </Link>,
                o.estado === "abierta" ? (
                  r.etapa(o.etapa)
                ) : (
                  <Estado key="e" tono={o.estado === "ganada" ? "correcto" : "riesgo"}>
                    {o.estado === "ganada" ? "Ganada" : "Perdida"}
                  </Estado>
                ),
                importeDe(o),
              ],
            }))}
            vacio={<p>Todavía no se le ha ofrecido nada.</p>}
          />
          <details>
            <summary>Abrir una oportunidad</summary>
            <Formulario accion={crearOportunidad} boton="Abrir oportunidad" enCurso="Abriendo…" enfasis="principal">
              <input type="hidden" name="contacto_id" value={c.id} />
              <DatosDeVenta />
            </Formulario>
          </details>
        </section>
        <section>
          <h2>Pendiente</h2>
          <TareasPendientes tareas={pendientes.filas} />
        </section>
        <section>
          <h2>Seguimiento</h2>
          <div>
            <Seguimiento contacto={c.id} correo={c.correo} noEscribir={c.no_escribir} />
            <details>
              <summary>Cambiar datos del contacto</summary>
              <Formulario key={`${c.nombre}${c.empresa}${c.correo}${c.telefono}`} accion={cambiarContacto} boton="Guardar datos" enCurso="Guardando…">
                <input type="hidden" name="id" value={c.id} />
                <DatosDeContacto de={c} />
              </Formulario>
            </details>
            {(!c.no_escribir || r.puede("correo:volver_a_permitir")) && (
              <details>
                <summary>{c.no_escribir ? "Volver a permitir correos" : "Dejar de enviarle correos"}</summary>
                <p>
                  {c.no_escribir
                    ? "Hágalo solo si la persona lo pidió. Queda registrado quién lo cambió."
                    : "No saldrá ningún correo más para esta persona, tampoco los que esperan. Solo quien administra puede deshacerlo."}
                </p>
                <Formulario accion={cambiarPreferencia} boton={c.no_escribir ? "Volver a permitir" : "Dejar de enviar"} enCurso="Guardando…" enfasis={c.no_escribir ? undefined : "peligro"}>
                  <input type="hidden" name="id" value={c.id} />
                  <input type="hidden" name="no_escribir" value={c.no_escribir ? "no" : "si"} />
                </Formulario>
              </details>
            )}
          </div>
        </section>
        <section>
          <h2>Historia</h2>
          <Historia actividades={c.actividades} />
        </section>
      </div>
    </>
  );
}
