"use client";

import { createContext, startTransition, useActionState, useContext, useEffect, useId, useRef } from "react";
import { usePathname } from "next/navigation";
import { ENTRADA_UNICA } from "../entorno.ts";
import type { Accion, EstadoDeFormulario } from "../estado.ts";
import { EnlaceDeActivacion } from "./EnlaceDeActivacion.tsx";
import { UnaSolaVez } from "./UnaSolaVez.tsx";

const Contexto = createContext<EstadoDeFormulario>({});

type Props = {
  accion: Accion;
  boton: React.ReactNode;
  /** Qué dice el botón mientras trabaja. */
  enCurso: string;
  enfasis?: "principal" | "peligro";
  children?: React.ReactNode;
};

/** Formulario con sus estados: enviando, error por campo, error general y hecho. */
export function Formulario({ accion, boton, enCurso, enfasis, children }: Props) {
  const [estado, enviar, pendiente] = useActionState(accion, {});
  const formulario = useRef<HTMLFormElement>(null);
  const ruta = usePathname();

  useEffect(() => {
    if (estado.hecho) formulario.current?.reset();
    else formulario.current?.querySelector<HTMLElement>("[aria-invalid=true], [data-enfocar]")?.focus();
  }, [estado]);

  return (
    <Contexto value={estado}>
      <form
        ref={formulario}
        className="formulario"
        action={enviar}
        onSubmit={(evento) => {
          // Sin esto React vacía los campos también cuando hay un error.
          evento.preventDefault();
          const datos = new FormData(evento.currentTarget);
          if (!pendiente) startTransition(() => enviar(datos));
        }}
      >
        {children}
        {estado.pideIdentidad && (
          <fieldset className="identidad">
            <legend>Confirme que es usted</legend>
            {ENTRADA_UNICA ? (
              <>
                <p>Vuelva a escribir la clave de su cuenta de la empresa. Al regresar, repita la operación.</p>
                <a className="boton" href={`/entrar/iniciar?${new URLSearchParams({ confirmar: "si", volver: ruta })}`} data-enfocar>
                  Confirmar con su cuenta
                </a>
              </>
            ) : (
              <>
                <p>Esta operación pide de nuevo su clave y el código de su aplicación.</p>
                <Campo nombre="confirmar_clave" etiqueta="Su clave" type="password" autoComplete="current-password" required data-enfocar />
                <CampoDeCodigo nombre="confirmar_codigo" />
              </>
            )}
          </fieldset>
        )}
        <div className="acciones">
          <button className="boton" data-enfasis={enfasis} aria-disabled={pendiente}>
            {pendiente ? enCurso : boton}
          </button>
          <p className="respuesta" role="status">
            {!pendiente && estado.hecho}
          </p>
        </div>
        {estado.error && !pendiente && (
          <p className="error" role="alert">
            {estado.error}
          </p>
        )}
        {estado.tokenDeActivacion && <EnlaceDeActivacion token={estado.tokenDeActivacion} />}
        {estado.secreto && (
          <UnaSolaVez valor={estado.secreto} boton="Copiar token">
            <strong>Guárdelo ahora en el sistema que lo va a usar.</strong> Se muestra una sola vez.
          </UnaSolaVez>
        )}
      </form>
    </Contexto>
  );
}

type PropsDeCampo = {
  nombre: string;
  etiqueta: string;
  ayuda?: string;
  children?: (atributos: { id: string; name: string; "aria-invalid"?: true; "aria-describedby"?: string }) => React.ReactNode;
} & Omit<React.ComponentProps<"input">, "children" | "name" | "id">;

/** Etiqueta visible, ayuda encima del control y error debajo, enlazados para el lector de pantalla. */
export function Campo({ nombre, etiqueta, ayuda, children, ...entrada }: PropsDeCampo) {
  const error = useContext(Contexto).campos?.[nombre];
  const id = useId();
  const atributos = {
    id,
    name: nombre,
    ...(error && { "aria-invalid": true as const }),
    "aria-describedby": [ayuda && `${id}-ayuda`, error && `${id}-error`].filter(Boolean).join(" ") || undefined,
  };
  return (
    <div className="campo">
      <label htmlFor={id}>{etiqueta}</label>
      {ayuda && (
        <p id={`${id}-ayuda`} className="ayuda">
          {ayuda}
        </p>
      )}
      {children ? children(atributos) : <input {...atributos} {...entrada} />}
      {error && (
        <p id={`${id}-error`} className="error">
          {error}
        </p>
      )}
    </div>
  );
}

export function AreaDeTexto({ nombre, etiqueta, ayuda, ...area }: Omit<PropsDeCampo, "children" | keyof React.ComponentProps<"input">> & Omit<React.ComponentProps<"textarea">, "name" | "id">) {
  return (
    <Campo nombre={nombre} etiqueta={etiqueta} ayuda={ayuda}>
      {(atributos) => <textarea rows={5} {...atributos} {...area} />}
    </Campo>
  );
}

export function Seleccion({
  nombre,
  etiqueta,
  ayuda,
  opciones,
  ...lista
}: { nombre: string; etiqueta: string; ayuda?: string; opciones: { valor: string; texto: string }[] } & Omit<React.ComponentProps<"select">, "name" | "id" | "children">) {
  return (
    <Campo nombre={nombre} etiqueta={etiqueta} ayuda={ayuda}>
      {(atributos) => (
        <select {...atributos} {...lista}>
          {opciones.map((o) => (
            <option key={o.valor} value={o.valor}>
              {o.texto}
            </option>
          ))}
        </select>
      )}
    </Campo>
  );
}

export function CampoDeCodigo({ nombre }: { nombre: string }) {
  return (
    <Campo
      nombre={nombre}
      etiqueta="Código de 6 números"
      ayuda="Lo da su aplicación de autenticación y cambia cada 30 segundos."
      className="codigo"
      inputMode="numeric"
      autoComplete="one-time-code"
      spellCheck={false}
      maxLength={7}
      required
    />
  );
}
