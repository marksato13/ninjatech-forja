import type { ReactNode } from "react";
import { Acciones } from "@/componentes/Acciones";
import { Plano } from "@/componentes/Plano";
import { anclaDe, type SeccionSitio } from "@/contenido/esquema";

type Propiedades = { seccion: SeccionSitio; esPrimera: boolean };

/** Título en una columna y contenido en la otra, para recorrer la página por los títulos. */
function ConTitulo({ id, titulo, children }: { id: string; titulo: ReactNode; children: ReactNode }) {
  return (
    <section id={id} className="seccion">
      <div className="contenedor con-titulo">
        <div>{titulo}</div>
        <div>{children}</div>
      </div>
    </section>
  );
}

export function Seccion({ seccion, esPrimera }: Propiedades) {
  // Un solo h1 por página: lo lleva la primera sección.
  const Titulo = esPrimera ? "h1" : "h2";
  const Subtitulo = esPrimera ? "h2" : "h3";
  const id = anclaDe(seccion);

  switch (seccion.tipo) {
    case "portada":
      return (
        <section id={id} className="portada">
          <div className="contenedor" data-con-plano={seccion.plano !== undefined}>
            <div>
              <Titulo data-corto={seccion.titular.length <= 40}>{seccion.titular}</Titulo>
              <p className="entrada">{seccion.entrada}</p>
              <Acciones acciones={seccion.acciones} />
            </div>
            {seccion.plano && <Plano plano={seccion.plano} />}
          </div>
        </section>
      );

    case "servicios":
      return (
        <ConTitulo
          id={id}
          titulo={
            <>
              <Titulo>{seccion.titulo}</Titulo>
              {seccion.introduccion && <p>{seccion.introduccion}</p>}
            </>
          }
        >
          <ul className="servicios">
            {seccion.elementos.map((servicio) => (
              <li key={servicio.titulo}>
                <Subtitulo>
                  {servicio.destino ? <a href={servicio.destino}>{servicio.titulo}</a> : servicio.titulo}
                </Subtitulo>
                <p>{servicio.descripcion}</p>
              </li>
            ))}
          </ul>
        </ConTitulo>
      );

    case "cifras":
      return (
        <ConTitulo id={id} titulo={<Titulo>{seccion.titulo}</Titulo>}>
          <dl className="cifras">
            {seccion.elementos.map((cifra) => (
              <div key={cifra.etiqueta}>
                <dt>{cifra.etiqueta}</dt>
                <dd>{cifra.valor}</dd>
                <dd className="nota">Fuente: {cifra.fuente}</dd>
              </div>
            ))}
          </dl>
        </ConTitulo>
      );

    case "testimonios":
      return (
        <ConTitulo id={id} titulo={<Titulo>{seccion.titulo}</Titulo>}>
          {seccion.elementos.map((testimonio) => (
            <figure key={testimonio.persona} className="testimonio">
              <blockquote>
                <p>{testimonio.cita}</p>
              </blockquote>
              <figcaption>
                {testimonio.persona}, {testimonio.cargo} en {testimonio.empresa}
              </figcaption>
            </figure>
          ))}
        </ConTitulo>
      );

    case "preguntas":
      return (
        <ConTitulo id={id} titulo={<Titulo>{seccion.titulo}</Titulo>}>
          {seccion.elementos.map((elemento) => (
            <details key={elemento.pregunta} className="pregunta">
              <summary>{elemento.pregunta}</summary>
              <p>{elemento.respuesta}</p>
            </details>
          ))}
        </ConTitulo>
      );

    case "texto":
      return (
        <ConTitulo id={id} titulo={<Titulo>{seccion.titulo}</Titulo>}>
          <div className="prosa">
            {seccion.cuerpo.map((parrafo) => (
              <p key={parrafo}>{parrafo}</p>
            ))}
          </div>
        </ConTitulo>
      );

    case "llamada":
      return (
        <section id={id} className="llamada">
          <div className="contenedor">
            <Titulo>{seccion.titular}</Titulo>
            {seccion.entrada && <p className="entrada">{seccion.entrada}</p>}
            <Acciones acciones={seccion.acciones} />
          </div>
        </section>
      );
  }
}
