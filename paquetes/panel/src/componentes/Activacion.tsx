"use client";

import { useSyncExternalStore } from "react";
import { activar } from "../acciones/acceso.ts";
import { Campo, Formulario } from "./Formulario.tsx";

const escuchar = (avisar: () => void) => {
  window.addEventListener("hashchange", avisar);
  return () => window.removeEventListener("hashchange", avisar);
};

export function Activacion({ soporte }: { soporte: string }) {
  const token = useSyncExternalStore(escuchar, () => window.location.hash.slice(1), () => null);
  if (token === "") {
    return (
      <p>
        A este enlace le falta una parte. Ábralo de nuevo desde el mensaje que recibió o escriba a{" "}
        <a href={`mailto:${soporte}`}>{soporte}</a>.
      </p>
    );
  }
  return (
    <Formulario accion={activar} boton="Guardar clave" enCurso="Guardando…" enfasis="principal">
      <input type="hidden" name="token" value={token ?? ""} />
      <Campo nombre="clave" etiqueta="Clave nueva" ayuda="12 caracteres o más. Una frase es más fácil de recordar." type="password" autoComplete="new-password" minLength={12} maxLength={128} required />
      <Campo nombre="repetida" etiqueta="Repita la clave" type="password" autoComplete="new-password" required />
    </Formulario>
  );
}
