import { AreaDeTexto, Campo, Formulario, Seleccion } from "@forja/panel/componentes/Formulario";
import type { Metadata } from "next";
import { crearSolicitud } from "@/lib/acciones";
import { clientes, resumen } from "@/lib/datos";

export const metadata: Metadata = { title: "Nueva solicitud" };

export default async function NuevaSolicitud() {
  const equipo = (await resumen()).vista === "equipo";
  const opciones = equipo ? await clientes() : [];
  return (
    <>
      <header className="titulo">
        <h1>{equipo ? "Registrar una solicitud" : "¿En qué necesita ayuda?"}</h1>
      </header>
      <Formulario accion={crearSolicitud} boton="Enviar solicitud" enCurso="Enviando…" enfasis="principal">
        {equipo && (
          <Seleccion
            nombre="cliente_id"
            etiqueta="Cliente"
            required
            defaultValue=""
            opciones={[{ valor: "", texto: "Elija un cliente" }, ...opciones.map((c) => ({ valor: c.id, texto: c.razon_social }))]}
          />
        )}
        <Campo nombre="asunto" etiqueta="Asunto" ayuda="En una frase: qué pasa y dónde." required minLength={3} maxLength={160} />
        <AreaDeTexto nombre="texto" etiqueta="Detalle" ayuda="Desde cuándo ocurre, a quién afecta y qué mensaje aparece." required maxLength={4000} rows={7} />
      </Formulario>
    </>
  );
}
