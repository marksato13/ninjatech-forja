"use client";

import { useState } from "react";

type Props = { valor: string; boton: string; children: React.ReactNode };

/** Un enlace o una clave que no se puede volver a ver. */
export function UnaSolaVez({ valor, boton, children }: Props) {
  const [copiado, setCopiado] = useState<boolean | null>(null);
  return (
    <div className="enlace-unico">
      <p>{children}</p>
      <code>{valor}</code>
      <div className="acciones">
        <button
          type="button"
          className="boton"
          onClick={() => navigator.clipboard.writeText(valor).then(() => setCopiado(true), () => setCopiado(false))}
        >
          {boton}
        </button>
        <p role="status">{copiado === null ? "" : copiado ? "Copiado." : "No se pudo copiar. Selecciónelo a mano."}</p>
      </div>
    </div>
  );
}
