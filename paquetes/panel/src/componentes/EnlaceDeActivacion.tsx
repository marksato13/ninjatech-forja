"use client";

import { useState } from "react";

/** El token va tras la almohadilla: así no queda en los registros de ningún servidor. */
export function EnlaceDeActivacion({ token }: { token: string }) {
  const [copiado, setCopiado] = useState<boolean | null>(null);
  const enlace = `${window.location.origin}/activar#${token}`;
  return (
    <div className="enlace-unico">
      <p>
        <strong>Envíe este enlace a la persona.</strong> Se muestra una sola vez y vence en 72 horas.
      </p>
      <code>{enlace}</code>
      <div className="acciones">
        <button
          type="button"
          className="boton"
          onClick={() => navigator.clipboard.writeText(enlace).then(() => setCopiado(true), () => setCopiado(false))}
        >
          Copiar enlace
        </button>
        <p role="status">{copiado === null ? "" : copiado ? "Copiado." : "No se pudo copiar. Selecciónelo a mano."}</p>
      </div>
    </div>
  );
}
