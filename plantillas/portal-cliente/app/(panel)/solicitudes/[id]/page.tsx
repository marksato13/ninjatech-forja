import { Estado } from "@forja/panel/componentes/Estado";
import { AreaDeTexto, Formulario, Seleccion } from "@forja/panel/componentes/Formulario";
import { momento } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { responder } from "@/lib/acciones";
import { estadoDeSolicitud, resumen, solicitud } from "@/lib/datos";

type Props = PageProps<"/solicitudes/[id]">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await solicitud((await params).id)).asunto };
}

export default async function DetalleDeSolicitud({ params }: Props) {
  const { id } = await params;
  const [r, s] = await Promise.all([resumen(), solicitud(id)]);
  const equipo = r.vista === "equipo";
  const estado = estadoDeSolicitud(s.estado, r.vista);
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/solicitudes">Solicitudes</Link>
          <h1>{s.asunto}</h1>
          <p>
            Número {s.numero}
            {equipo && `, de ${s.cliente}`}
          </p>
          <Estado tono={estado.tono}>{estado.texto}</Estado>
        </div>
      </header>

      <section aria-labelledby="conversacion">
        <h2 id="conversacion">Conversación</h2>
        <ol className="ramas">
          {s.mensajes.map((m) => (
            <li key={m.id} data-equipo={m.del_equipo || undefined}>
              <p>
                <strong>{m.autor}</strong>
                <span>{m.del_equipo ? "Equipo" : "Cliente"}</span>
                <time dateTime={m.creado_en}>{momento(m.creado_en)}</time>
              </p>
              <p className="mensaje">{m.texto}</p>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="responder">
        <h2 id="responder">{s.estado === "resuelta" ? "¿Falta algo?" : "Responder"}</h2>
        {s.estado === "resuelta" && !equipo && <p>Si escribe, la solicitud vuelve a abrirse.</p>}
        <Formulario accion={responder} boton="Enviar mensaje" enCurso="Enviando…" enfasis="principal">
          <input type="hidden" name="id" value={s.id} />
          <AreaDeTexto nombre="texto" etiqueta="Mensaje" ayuda={equipo ? "El cliente verá todo lo que escriba." : undefined} required maxLength={4000} />
          {equipo && (
            <Seleccion
              nombre="estado"
              etiqueta="Después de enviar"
              defaultValue="esperando_cliente"
              opciones={[
                { valor: "esperando_cliente", texto: "Esperar la respuesta del cliente" },
                { valor: "en_curso", texto: "Seguir trabajando en ella" },
                { valor: "resuelta", texto: "Darla por resuelta" },
              ]}
            />
          )}
        </Formulario>
      </section>
    </>
  );
}
