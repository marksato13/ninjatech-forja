import { quitarAcceso } from "../acciones/cuenta.ts";
import { Formulario } from "./Formulario.tsx";

/** Pide un segundo clic: quien pierde el acceso deja de ver sus datos en el acto. */
export function QuitarAcceso({ membresia, persona }: { membresia: string; persona: string }) {
  return (
    <details>
      <summary>Quitar acceso</summary>
      <p>{persona} dejará de entrar desde este momento.</p>
      <Formulario accion={quitarAcceso} boton="Quitar acceso" enCurso="Quitando…" enfasis="peligro">
        <input type="hidden" name="id" value={membresia} />
      </Formulario>
    </details>
  );
}
