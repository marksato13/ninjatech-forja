import Form from "next/form";

export function Buscador({ valor }: { valor?: string }) {
  return (
    <Form action="/buscar" role="search" className="buscador">
      <div className="campo">
        <label htmlFor="buscador">Buscar personas, documentos o comunicados</label>
        <input id="buscador" name="q" type="search" defaultValue={valor} required minLength={2} maxLength={100} autoComplete="off" />
      </div>
      <button className="boton">Buscar</button>
    </Form>
  );
}
