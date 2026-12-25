import { Formulario } from "@forja/panel/componentes/Formulario";
import type { Accion } from "@forja/panel/estado";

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
