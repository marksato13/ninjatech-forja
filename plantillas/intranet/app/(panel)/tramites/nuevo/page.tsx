import { AreaDeTexto, Campo, Formulario } from "@forja/panel/componentes/Formulario";
import type { Metadata } from "next";
import Link from "next/link";
import { pedirTramite } from "@/lib/acciones";
import { flujos } from "@/lib/datos";

export const metadata: Metadata = { title: "Pedir un trámite" };

export default async function NuevoTramite({ searchParams }: PageProps<"/tramites/nuevo">) {
  const [{ tipo }, todos] = await Promise.all([searchParams, flujos()]);
  const flujo = todos.find((f) => f.clave === tipo);
  if (!flujo) {
    return (
      <>
        <header className="titulo">
          <h1>¿Qué necesita pedir?</h1>
        </header>
        <ul className="ramas">
          {todos.map((f) => (
            <li key={f.clave}>
              <Link href={`/tramites/nuevo?tipo=${f.clave}`}>{f.nombre}</Link>
              <p>
                <span>Pasa por: {f.pasos.join(", luego ").toLowerCase()}</span>
              </p>
            </li>
          ))}
        </ul>
      </>
    );
  }
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/tramites/nuevo">Elegir otro trámite</Link>
          <h1>{flujo.nombre}</h1>
          <p>Pasa por: {flujo.pasos.join(", luego ").toLowerCase()}.</p>
        </div>
      </header>
      <Formulario accion={pedirTramite} boton="Enviar trámite" enCurso="Enviando…" enfasis="principal">
        <input type="hidden" name="flujo" value={flujo.clave} />
        <Campo nombre="asunto" etiqueta="Asunto" ayuda="En una frase, para reconocerlo en la lista." required minLength={3} maxLength={160} autoComplete="off" />
        <AreaDeTexto nombre="detalle" etiqueta="Detalle" ayuda={flujo.ayuda} required maxLength={4000} />
      </Formulario>
    </>
  );
}
