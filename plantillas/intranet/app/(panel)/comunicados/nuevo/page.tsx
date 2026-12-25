import { AreaDeTexto, Campo, Formulario, Seleccion } from "@forja/panel/componentes/Formulario";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { publicarComunicado } from "@/lib/acciones";
import { resumen } from "@/lib/datos";

export const metadata: Metadata = { title: "Escribir un comunicado" };

export default async function NuevoComunicado() {
  const r = await resumen();
  if (!r.puede("comunicado:publicar")) notFound();
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/comunicados">Comunicados</Link>
          <h1>Escribir un comunicado</h1>
        </div>
      </header>
      <Formulario accion={publicarComunicado} boton="Publicar comunicado" enCurso="Publicando…" enfasis="principal">
        <Campo nombre="titulo" etiqueta="Título" required minLength={3} maxLength={160} autoComplete="off" />
        <AreaDeTexto nombre="texto" etiqueta="Texto" ayuda="Qué cambia, desde cuándo y qué tiene que hacer cada quien." required maxLength={8000} rows={8} />
        <Seleccion
          nombre="area"
          etiqueta="Para quién"
          defaultValue=""
          opciones={[{ valor: "", texto: "Toda la empresa" }, ...r.areas.map((a) => ({ valor: a, texto: a }))]}
        />
        <Seleccion
          nombre="pide_confirmar"
          etiqueta="¿Deben confirmar que lo leyeron?"
          ayuda="Si lo pide, verá quiénes faltan."
          defaultValue="no"
          opciones={[
            { valor: "no", texto: "No hace falta" },
            { valor: "si", texto: "Sí, cada persona" },
          ]}
        />
      </Formulario>
    </>
  );
}
