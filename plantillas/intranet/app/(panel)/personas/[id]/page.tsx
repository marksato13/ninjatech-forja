import { Estado } from "@forja/panel/componentes/Estado";
import { Campo, Formulario, Seleccion } from "@forja/panel/componentes/Formulario";
import { QuitarAcceso } from "@forja/panel/componentes/QuitarAcceso";
import { sesionActual } from "@forja/panel/sesion";
import type { Metadata } from "next";
import Link from "next/link";
import { cambiarRol, devolverAcceso, guardarFicha } from "@/lib/acciones";
import { persona, personas, resumen } from "@/lib/datos";

type Props = PageProps<"/personas/[id]">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await persona((await params).id)).nombre };
}

export default async function FichaDePersona({ params }: Props) {
  const [r, yo, p] = await Promise.all([resumen(), sesionActual(), persona((await params).id)]);
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/personas">Personas</Link>
          <h1>{p.nombre}</h1>
          {p.cargo && <p>{p.cargo}</p>}
          {!p.con_acceso && <Estado tono="neutro">Sin acceso</Estado>}
        </div>
      </header>
      <dl className="datos">
        <dt>Correo</dt>
        <dd>
          <a href={`mailto:${p.correo}`}>{p.correo}</a>
        </dd>
        <dt>Área</dt>
        <dd>{p.area ?? "Sin asignar"}</dd>
        <dt>Teléfono</dt>
        <dd>{p.telefono ?? "Sin registrar"}</dd>
        <dt>Reporta a</dt>
        <dd>{p.jefe_id ? <Link href={`/personas/${p.jefe_id}`}>{p.jefe}</Link> : "Nadie"}</dd>
      </dl>
      {r.puede("persona:gestionar") && <Gestion p={p} areas={r.areas} esQuienMira={p.id === yo.id} />}
    </>
  );
}

type PropsDeGestion = { p: Awaited<ReturnType<typeof persona>>; areas: string[]; esQuienMira: boolean };

async function Gestion({ p, areas, esQuienMira }: PropsDeGestion) {
  const candidatos = (await personas()).filter((c) => c.con_acceso && c.id !== p.id);
  return (
    <>
      <section>
        <h2>Cambiar la ficha</h2>
        <Formulario accion={guardarFicha} boton="Guardar ficha" enCurso="Guardando…" enfasis="principal">
          <input type="hidden" name="id" value={p.id} />
          <Campo nombre="area" etiqueta="Área" ayuda="Escríbala igual que las demás: decide qué comunicados y trámites le llegan." defaultValue={p.area ?? ""} list="areas" maxLength={80} autoComplete="off" />
          <datalist id="areas">
            {areas.map((a) => (
              <option key={a} value={a} />
            ))}
          </datalist>
          <Campo nombre="cargo" etiqueta="Cargo" defaultValue={p.cargo ?? ""} maxLength={120} autoComplete="off" />
          <Campo nombre="telefono" etiqueta="Teléfono" defaultValue={p.telefono ?? ""} maxLength={40} autoComplete="off" />
          <Seleccion
            // Con otra clave se dibuja de nuevo y muestra lo guardado al vaciarse el formulario.
            key={p.jefe_id}
            nombre="jefe_id"
            etiqueta="Reporta a"
            ayuda="Es quien aprueba sus trámites."
            defaultValue={p.jefe_id ?? ""}
            opciones={[{ valor: "", texto: "Nadie: aprueba quien administra" }, ...candidatos.map((c) => ({ valor: c.id, texto: c.nombre }))]}
          />
        </Formulario>
      </section>

      {!esQuienMira && (
        <section>
          <h2>Acceso</h2>
          {p.con_acceso ? (
            <>
              <Formulario accion={cambiarRol} boton="Cambiar rol" enCurso="Cambiando…">
                <input type="hidden" name="id" value={p.membresia_id} />
                <Seleccion
                  key={p.rol}
                  nombre="rol"
                  etiqueta="Rol"
                  defaultValue={p.rol}
                  opciones={[
                    { valor: "usuario", texto: "Usa la intranet" },
                    { valor: "admin", texto: "Administra: aprueba, publica y decide quién entra" },
                  ]}
                />
              </Formulario>
              <QuitarAcceso membresia={p.membresia_id} persona={p.nombre} />
            </>
          ) : (
            <Formulario accion={devolverAcceso} boton="Devolver acceso" enCurso="Devolviendo…">
              <input type="hidden" name="id" value={p.id} />
            </Formulario>
          )}
        </section>
      )}
    </>
  );
}
