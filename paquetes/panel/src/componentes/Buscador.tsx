import Form from "next/form";

type Props = { ruta: string; etiqueta: string; valor?: string; obligatorio?: boolean };

/** Busca con la dirección de la página: el resultado se puede guardar y compartir. */
export function Buscador({ ruta, etiqueta, valor, obligatorio }: Props) {
  return (
    <Form action={ruta} role="search" className="buscador">
      <div className="campo">
        <label htmlFor="buscador">{etiqueta}</label>
        <input id="buscador" name="q" type="search" defaultValue={valor} required={obligatorio} minLength={2} maxLength={100} autoComplete="off" />
      </div>
      <button className="boton">Buscar</button>
    </Form>
  );
}
