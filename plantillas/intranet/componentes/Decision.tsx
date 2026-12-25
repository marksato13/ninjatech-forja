import { AreaDeTexto, Formulario, Seleccion } from "@forja/panel/componentes/Formulario";
import type { Accion } from "@forja/panel/estado";

/** Aprobar o rechazar un paso de un trámite o una versión de un documento. */
export function Decision({ accion, children }: { accion: Accion; children: React.ReactNode }) {
  return (
    <Formulario accion={accion} boton="Guardar decisión" enCurso="Guardando…" enfasis="principal">
      {children}
      <Seleccion
        nombre="decision"
        etiqueta="Decisión"
        required
        defaultValue=""
        opciones={[
          { valor: "", texto: "Elija una" },
          { valor: "aprobar", texto: "Aprobar" },
          { valor: "rechazar", texto: "Rechazar" },
        ]}
      />
      <AreaDeTexto nombre="motivo" etiqueta="Comentario" ayuda="Obligatorio si rechaza. Lo verá quien lo envió." maxLength={1000} rows={3} />
    </Formulario>
  );
}
