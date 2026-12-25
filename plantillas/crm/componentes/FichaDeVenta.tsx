import { Estado } from "@forja/panel/componentes/Estado";
import { Formulario, Seleccion } from "@forja/panel/componentes/Formulario";
import { cuenta, dia, diaCivil } from "@forja/panel/formato";
import Link from "next/link";
import { asignarOportunidad, cambiarOportunidad, cerrarOportunidad, moverOportunidad, reabrirOportunidad } from "@/lib/acciones";
import { importeDe, type Ficha, type Resumen, type Tarea } from "@/lib/datos";
import { DatosDeVenta } from "./DatosDeVenta";
import { Historia } from "./Historia";
import { Seguimiento, TareasPendientes } from "./Seguimiento";
import { Telefono } from "./Telefono";

type Props = { r: Resumen; f: Ficha; tareas: Tarea[]; yo: string; ultimas?: number; titulos?: "h2" | "h3" };

/** Una oportunidad entera. La misma en la ficha lateral del embudo y en su página. */
export function FichaDeVenta({ r, f, tareas, yo, ultimas, titulos: Nivel = "h3" }: Props) {
  const abierta = f.estado === "abierta";
  const actividades = f.actividades.slice(0, ultimas);
  return (
    <>
      <dl className="datos">
        <dt>Etapa</dt>
        <dd className="junto">
          {abierta ? (
            <>
              <span>
                {r.etapa(f.etapa)}, {f.dias_en_etapa === 0 ? "desde hoy" : `hace ${cuenta(f.dias_en_etapa, "día", "días")}`}
              </span>
              {f.detenida && <Estado tono="aviso">Sin avanzar</Estado>}
            </>
          ) : (
            <>
              <Estado tono={f.estado === "ganada" ? "correcto" : "riesgo"}>{f.estado === "ganada" ? "Ganada" : "Perdida"}</Estado>
              <span>
                {f.cerrada_en && dia(f.cerrada_en)}
                {f.motivo_perdida && `. ${f.motivo_perdida}`}
              </span>
            </>
          )}
        </dd>
        <dt>Importe</dt>
        <dd>{importeDe(f)}</dd>
        {f.cierre_previsto && (
          <>
            <dt>Se espera cerrar</dt>
            <dd>{diaCivil(f.cierre_previsto)}</dd>
          </>
        )}
        <dt>Responsable</dt>
        <dd>{f.responsable ?? "Nadie todavía"}</dd>
        <dt>Contacto</dt>
        <dd>
          <Link href={`/contactos/${f.contacto_id}`}>{f.contacto}</Link>
          {f.empresa && `, ${f.empresa}`}
        </dd>
        {f.telefono && (
          <>
            <dt>Teléfono</dt>
            <dd>
              <Telefono numero={f.telefono} />
            </dd>
          </>
        )}
        {f.correo && (
          <>
            <dt>Correo</dt>
            <dd className="junto">
              {f.correo} {f.no_escribir && <Estado tono="riesgo">No quiere correos</Estado>}
            </dd>
          </>
        )}
      </dl>

      {abierta ? (
        <>
          {!f.responsable && !r.puede("crm:asignar") && (
            <Formulario accion={asignarOportunidad} boton="Tomar esta oportunidad" enCurso="Guardando…" enfasis="principal">
              <input type="hidden" name="id" value={f.id} />
              <input type="hidden" name="responsable_id" value={yo} />
            </Formulario>
          )}
          <Formulario key={f.etapa} accion={moverOportunidad} boton="Mover" enCurso="Moviendo…">
            <input type="hidden" name="id" value={f.id} />
            <input type="hidden" name="desde" value={f.etapa} />
            <Seleccion
              nombre="hasta"
              etiqueta="Mover a"
              defaultValue={f.etapa}
              opciones={r.etapas.map((e) => ({ valor: e.clave, texto: e.nombre }))}
            />
          </Formulario>
          <section>
            <Nivel>Pendiente</Nivel>
            <TareasPendientes tareas={tareas} />
          </section>
        </>
      ) : (
        <Formulario accion={reabrirOportunidad} boton="Reabrir" enCurso="Reabriendo…">
          <input type="hidden" name="id" value={f.id} />
        </Formulario>
      )}

      <section>
        <Nivel>Seguimiento</Nivel>
        <div>
          <Seguimiento contacto={f.contacto_id} oportunidad={f.id} correo={f.correo} noEscribir={f.no_escribir} />
          {abierta && (
            <>
              {r.puede("crm:asignar") && (
                <details>
                  <summary>Cambiar responsable</summary>
                  <Formulario key={f.responsable_id} accion={asignarOportunidad} boton="Guardar responsable" enCurso="Guardando…">
                    <input type="hidden" name="id" value={f.id} />
                    <Seleccion
                      nombre="responsable_id"
                      etiqueta="Quién la lleva"
                      defaultValue={f.responsable_id ?? ""}
                      opciones={[{ valor: "", texto: "Nadie todavía" }, ...r.equipo.map((p) => ({ valor: p.clave, texto: p.nombre }))]}
                    />
                  </Formulario>
                </details>
              )}
              <details>
                <summary>Cambiar datos de la venta</summary>
                <Formulario key={`${f.titulo}${f.importe}${f.moneda}${f.cierre_previsto}`} accion={cambiarOportunidad} boton="Guardar datos" enCurso="Guardando…">
                  <input type="hidden" name="id" value={f.id} />
                  <DatosDeVenta de={f} />
                </Formulario>
              </details>
              <details>
                <summary>Cerrar la oportunidad</summary>
                <Formulario accion={cerrarOportunidad} boton="Cerrar oportunidad" enCurso="Cerrando…">
                  <input type="hidden" name="id" value={f.id} />
                  <p>Sus tareas pendientes se anulan. Se puede reabrir.</p>
                  <Seleccion
                    nombre="resultado"
                    etiqueta="Cómo terminó"
                    required
                    defaultValue=""
                    opciones={[
                      { valor: "", texto: "Elija una" },
                      { valor: "ganada", texto: "Ganada" },
                      { valor: "perdida", texto: "Perdida" },
                    ]}
                  />
                  <Seleccion
                    nombre="motivo"
                    etiqueta="Por qué se perdió"
                    ayuda="Solo si se perdió."
                    defaultValue=""
                    opciones={[{ valor: "", texto: "Sin motivo" }, ...r.motivos.map((m) => ({ valor: m, texto: m }))]}
                  />
                </Formulario>
              </details>
            </>
          )}
        </div>
      </section>

      <section>
        <Nivel>Historia</Nivel>
        <Historia actividades={actividades} />
        {actividades.length < f.actividades.length && <Link href={`/oportunidades/${f.id}`}>Ver toda la historia</Link>}
      </section>
    </>
  );
}
