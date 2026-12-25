"use client";

import { useActionState, useEffect, useRef } from "react";
import { entrar, verificarCodigo, type EstadoDeEntrada } from "../acciones/acceso.ts";
import { Campo, CampoDeCodigo } from "./Formulario.tsx";

function Error({ mensaje }: { mensaje?: string }) {
  return mensaje ? (
    <p className="error" role="alert">
      {mensaje}
    </p>
  ) : null;
}

/** Dos pasos en una página: la clave y, después, el código. */
export function Entrada({ volver }: { volver: string }) {
  const [inicio, enviarClave, comprobando] = useActionState(entrar, {} as EstadoDeEntrada);
  return inicio.paso ? (
    <SegundoPaso inicio={inicio} volver={volver} />
  ) : (
    <form action={enviarClave} className="formulario">
      <Campo nombre="correo" etiqueta="Correo" type="email" autoComplete="username" required />
      <Campo nombre="clave" etiqueta="Clave" type="password" autoComplete="current-password" required />
      <Error mensaje={comprobando ? undefined : inicio.error} />
      <button className="boton" data-enfasis="principal" aria-disabled={comprobando}>
        {comprobando ? "Comprobando…" : "Entrar"}
      </button>
    </form>
  );
}

function SegundoPaso({ inicio, volver }: { inicio: EstadoDeEntrada; volver: string }) {
  const [estado, enviar, comprobando] = useActionState(verificarCodigo, inicio);
  const paso = useRef<HTMLHeadingElement>(null);
  // La pantalla cambió sin navegar: el foco va al título para que se anuncie.
  useEffect(() => paso.current?.focus(), []);

  return (
    <form action={enviar} className="formulario">
      <input type="hidden" name="volver" value={volver} />
      <h2 ref={paso} tabIndex={-1}>
        {estado.paso === "inscribir" ? "Proteja su cuenta con un código" : "Falta su código"}
      </h2>
      {estado.paso === "inscribir" && estado.qr && (
        <>
          <p>
            Abra una aplicación de autenticación en su celular, como Google Authenticator, Microsoft Authenticator o
            Aegis, y lea este código. Solo se hace una vez.
          </p>
          <svg className="qr" role="img" aria-label="Código QR para la aplicación de autenticación" viewBox={`-3 -3 ${estado.qr.lado + 6} ${estado.qr.lado + 6}`}>
            <path d={estado.qr.trazo} />
          </svg>
          <details>
            <summary>No puedo leer el código</summary>
            <p>Escriba esta clave en la aplicación:</p>
            <code>{estado.secreto?.match(/.{1,4}/g)?.join(" ")}</code>
          </details>
        </>
      )}
      <CampoDeCodigo nombre="codigo" />
      <Error mensaje={comprobando ? undefined : estado.error} />
      <button className="boton" data-enfasis="principal" aria-disabled={comprobando}>
        {comprobando ? "Comprobando…" : "Confirmar código"}
      </button>
      {/* Recarga completa a propósito: vuelve al primer paso. */}
      <a href="/entrar">Usar otra cuenta</a>
    </form>
  );
}
