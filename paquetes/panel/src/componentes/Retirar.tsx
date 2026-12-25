import type { Accion } from "../estado.ts";
import { Formulario } from "./Formulario.tsx";

type Props = { accion: Accion; id: string; que: string; boton: string; enCurso: string; consecuencia: string };

/** Lo que no se deshace desde la pantalla pide un segundo clic y dice qué pasará. */
export function Retirar({ accion, id, que, boton, enCurso, consecuencia }: Props) {
  return (
    <details>
      <summary>{que}</summary>
      <p>{consecuencia}</p>
      <Formulario accion={accion} boton={boton} enCurso={enCurso} enfasis="peligro">
        <input type="hidden" name="id" value={id} />
      </Formulario>
    </details>
  );
}
