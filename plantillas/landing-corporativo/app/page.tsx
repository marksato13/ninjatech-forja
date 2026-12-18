import { sitio } from "@/contenido/cargar";
import type { AccionSitio, SeccionSitio } from "@/contenido/esquema";

/**
 * Portada.
 *
 * El orden de las secciones lo decide `contenido/sitio.json`, no este archivo.
 * Añadir, quitar o reordenar secciones para un cliente es editar el JSON.
 */
export default function Portada() {
  return (
    <>
      {sitio.portada.map((seccion, indice) => (
        <Seccion key={`${seccion.tipo}-${indice}`} seccion={seccion} esPrimera={indice === 0} />
      ))}
    </>
  );
}

function Acciones({ acciones }: { acciones: AccionSitio[] }) {
  if (acciones.length === 0) return null;

  return (
    <p className="acciones">
      {acciones.map((accion) => (
        <a key={accion.destino} href={accion.destino} data-enfasis={accion.enfasis}>
          {accion.etiqueta}
        </a>
      ))}
    </p>
  );
}

function Seccion({ seccion, esPrimera }: { seccion: SeccionSitio; esPrimera: boolean }) {
  // Un solo h1 por página: lo lleva la primera sección.
  const Titulo = esPrimera ? "h1" : "h2";

  switch (seccion.tipo) {
    case "portada":
      return (
        <section id="portada">
          <Titulo>{seccion.titular}</Titulo>
          <p>{seccion.entrada}</p>
          <Acciones acciones={seccion.acciones} />
        </section>
      );

    case "servicios":
      return (
        <section id="servicios">
          <Titulo>{seccion.titulo}</Titulo>
          {seccion.introduccion && <p>{seccion.introduccion}</p>}
          <ul>
            {seccion.elementos.map((servicio) => (
              <li key={servicio.titulo}>
                <h3>
                  {servicio.ruta ? <a href={servicio.ruta}>{servicio.titulo}</a> : servicio.titulo}
                </h3>
                <p>{servicio.descripcion}</p>
              </li>
            ))}
          </ul>
        </section>
      );

    case "cifras":
      return (
        <section id="cifras">
          <Titulo>{seccion.titulo}</Titulo>
          <dl>
            {seccion.elementos.map((cifra) => (
              <div key={cifra.etiqueta}>
                <dt>{cifra.etiqueta}</dt>
                <dd>
                  {cifra.valor} <small>Fuente: {cifra.fuente}</small>
                </dd>
              </div>
            ))}
          </dl>
        </section>
      );

    case "testimonios":
      return (
        <section id="testimonios">
          <Titulo>{seccion.titulo}</Titulo>
          {seccion.elementos.map((testimonio) => (
            <figure key={testimonio.persona}>
              <blockquote>
                <p>{testimonio.cita}</p>
              </blockquote>
              <figcaption>
                {testimonio.persona}, {testimonio.cargo} · {testimonio.empresa}
              </figcaption>
            </figure>
          ))}
        </section>
      );

    case "preguntas":
      return (
        <section id="preguntas">
          <Titulo>{seccion.titulo}</Titulo>
          {seccion.elementos.map((elemento) => (
            <details key={elemento.pregunta}>
              <summary>{elemento.pregunta}</summary>
              <p>{elemento.respuesta}</p>
            </details>
          ))}
        </section>
      );

    case "texto":
      return (
        <section id="texto">
          <Titulo>{seccion.titulo}</Titulo>
          {seccion.cuerpo.map((parrafo) => (
            <p key={parrafo.slice(0, 32)}>{parrafo}</p>
          ))}
        </section>
      );

    case "llamada":
      return (
        <section id="llamada">
          <Titulo>{seccion.titular}</Titulo>
          {seccion.entrada && <p>{seccion.entrada}</p>}
          <Acciones acciones={seccion.acciones} />
        </section>
      );
  }
}
