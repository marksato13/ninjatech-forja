import { Estado } from "@forja/panel/componentes/Estado";
import { AreaDeTexto, Campo, Formulario, Seleccion } from "@forja/panel/componentes/Formulario";
import { diaCivil } from "@forja/panel/formato";
import { anotar, crearTarea, escribirCorreo, hacerTarea } from "@/lib/acciones";
import { ESTADO_DE_TAREA, type Tarea } from "@/lib/datos";

type Con = { contacto: string; oportunidad?: string };

const Ocultos = ({ contacto, oportunidad }: Con) => (
  <>
    <input type="hidden" name="contacto_id" value={contacto} />
    <input type="hidden" name="oportunidad_id" value={oportunidad ?? ""} />
  </>
);

/** Lo que se hace a cada rato: anotar, escribir y dejar la siguiente tarea. */
export function Seguimiento({ correo, noEscribir, ...con }: Con & { correo: string | null; noEscribir: boolean }) {
  return (
    <div>
      <details>
        <summary>Anotar lo que se habló</summary>
        <Formulario accion={anotar} boton="Anotar" enCurso="Anotando…">
          <Ocultos {...con} />
          <Seleccion
            nombre="tipo"
            etiqueta="Qué fue"
            opciones={[
              { valor: "llamada", texto: "Llamada" },
              { valor: "reunion", texto: "Reunión" },
              { valor: "nota", texto: "Nota" },
            ]}
          />
          <AreaDeTexto nombre="texto" etiqueta="Qué se habló" required maxLength={4000} rows={3} />
        </Formulario>
      </details>
      {correo && !noEscribir && (
        <details>
          <summary>Escribir un correo</summary>
          <Formulario accion={escribirCorreo} boton="Enviar correo" enCurso="Enviando…">
            <Ocultos {...con} />
            <p>Para {correo}. Si responde, le llega a usted.</p>
            <Campo nombre="asunto" etiqueta="Asunto" required minLength={3} maxLength={160} autoComplete="off" />
            <AreaDeTexto nombre="texto" etiqueta="Correo" required maxLength={10000} rows={6} />
          </Formulario>
        </details>
      )}
      <details>
        <summary>Agregar una tarea</summary>
        <Formulario accion={crearTarea} boton="Agregar tarea" enCurso="Agregando…">
          <Ocultos {...con} />
          <Campo nombre="titulo" etiqueta="Qué hay que hacer" required minLength={3} maxLength={160} autoComplete="off" />
          <Campo nombre="vence_el" etiqueta="Para cuándo" type="date" required />
        </Formulario>
      </details>
    </div>
  );
}

export function TareasPendientes({ tareas }: { tareas: Tarea[] }) {
  if (tareas.length === 0) return <p>No hay tareas pendientes. Agregue la siguiente para no perder el hilo.</p>;
  return (
    <ul className="tareas">
      {tareas.map((t) => (
        <li key={t.id}>
          <div>
            <p>{t.titulo}</p>
            <p className="nota junto">
              <span>
                {diaCivil(t.vence_el)}
                {t.responsable && `, ${t.responsable}`}
              </span>
              {t.cuando !== "despues" && <Estado tono={ESTADO_DE_TAREA[t.cuando].tono}>{ESTADO_DE_TAREA[t.cuando].texto}</Estado>}
            </p>
          </div>
          <Hecha tarea={t} />
        </li>
      ))}
    </ul>
  );
}

export const Hecha = ({ tarea }: { tarea: Tarea }) => (
  <Formulario
    accion={hacerTarea}
    boton={
      <>
        Hecha <span className="oculto">{tarea.titulo}, {tarea.contacto}</span>
      </>
    }
    enCurso="Guardando…"
  >
    <input type="hidden" name="id" value={tarea.id} />
  </Formulario>
);
