"use client";

import { UnaSolaVez } from "./UnaSolaVez.tsx";

/** El token va tras la almohadilla: así no queda en los registros de ningún servidor. */
export function EnlaceDeActivacion({ token }: { token: string }) {
  return (
    <UnaSolaVez valor={`${window.location.origin}/activar#${token}`} boton="Copiar enlace">
      <strong>Envíe este enlace a la persona.</strong> Se muestra una sola vez y vence en 72 horas.
    </UnaSolaVez>
  );
}
