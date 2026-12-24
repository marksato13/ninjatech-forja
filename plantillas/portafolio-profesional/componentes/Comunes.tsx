import type { Portafolio, Trabajo } from "@/contenido/esquema";
import { archivo, enlaceWhatsApp } from "@/contenido/sitio";

type Con = { p: Portafolio };

/** Las imágenes van en una caja de proporción fija: la persona sube fotos sin conocer su tamaño. */
export function Imagen({ trabajo, primera = false }: { trabajo: Trabajo; primera?: boolean }) {
  if (!trabajo.imagen) return null;
  return (
    // eslint-disable-next-line @next/next/no-img-element -- la exportación estática no optimiza imágenes
    <img
      className="imagen"
      src={archivo(trabajo.imagen)}
      alt={trabajo.descripcionImagen ?? ""}
      loading={primera ? "eager" : "lazy"}
      fetchPriority={primera ? "high" : undefined}
    />
  );
}

export function Foto({ p }: Con) {
  if (!p.persona.foto) return null;
  // eslint-disable-next-line @next/next/no-img-element -- la exportación estática no optimiza imágenes
  return <img className="foto" src={archivo(p.persona.foto)} alt={p.persona.nombre} />;
}

export function Oficio({ p: { persona } }: Con) {
  return (
    <p className="oficio">
      {persona.profesion} en {persona.ciudad}
      {persona.especialidad && <span>{persona.especialidad}</span>}
    </p>
  );
}

export function Parrafos({ p }: Con) {
  return p.presentacion.parrafos.map((parrafo) => <p key={parrafo}>{parrafo}</p>);
}

export function DatosDe({ trabajo }: { trabajo: Trabajo }) {
  const datos = [
    { nombre: "Función", valor: trabajo.funcion },
    { nombre: "Estado", valor: trabajo.estado },
    ...(trabajo.lugar ? [{ nombre: "Lugar", valor: trabajo.lugar }] : []),
    ...trabajo.datos,
  ];
  return (
    <dl className="datos">
      {datos.map((d) => (
        <div key={d.nombre}>
          <dt>{d.nombre}</dt>
          <dd>{d.valor}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Servicios({ p: { servicios } }: Con) {
  return (
    <section className="servicios" id="servicios">
      <h2>{servicios.titulo}</h2>
      <ul>
        {servicios.elementos.map((s) => (
          <li key={s.titulo}>
            <h3>{s.titulo}</h3>
            <p>{s.descripcion}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function Formacion({ p }: Con) {
  if (p.formacion.length === 0 && !p.persona.colegiatura) return null;
  return (
    <section className="formacion" id="formacion">
      <h2>Formación</h2>
      <ul>
        {p.persona.colegiatura && <li>{p.persona.colegiatura}</li>}
        {p.formacion.map((f) => (
          <li key={f.titulo + f.anio}>
            {f.titulo}, {f.institucion}, {f.anio}
          </li>
        ))}
      </ul>
    </section>
  );
}

export function Preguntas({ p: { preguntas } }: Con) {
  if (preguntas.length === 0) return null;
  return (
    <section className="preguntas" id="preguntas">
      <h2>Antes de escribirme</h2>
      <div>
        {preguntas.map((q) => (
          <details key={q.pregunta}>
            <summary>{q.pregunta}</summary>
            <p>{q.respuesta}</p>
          </details>
        ))}
      </div>
    </section>
  );
}

export function Vias({ p: { contacto, redes } }: Con) {
  return (
    <ul className="vias">
      {contacto.whatsapp && (
        <li>
          <a className="principal" href={enlaceWhatsApp(contacto.whatsapp)}>
            Escribir por WhatsApp
          </a>
        </li>
      )}
      <li>
        <a href={`mailto:${contacto.correo}`}>{contacto.correo}</a>
      </li>
      {redes.map((r) => (
        <li key={r.url}>
          <a href={r.url}>{r.nombre}</a>
        </li>
      ))}
    </ul>
  );
}

export function Contacto({ p }: Con) {
  return (
    <footer className="contacto" id="contacto">
      <h2>Contacto</h2>
      <p>{p.contacto.invitacion}</p>
      {p.contacto.atencion && <p className="atencion">{p.contacto.atencion}</p>}
      <Vias p={p} />
    </footer>
  );
}
