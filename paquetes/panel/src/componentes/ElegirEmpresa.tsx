import { elegirEmpresa } from "../acciones/cuenta.ts";

type Membresia = { organizacion_id: string; razon_social: string };

export function ElegirEmpresa({ membresias, actual }: { membresias: Membresia[]; actual?: string }) {
  return (
    <form action={elegirEmpresa} className="formulario">
      <div className="campo">
        <label htmlFor="empresa">Con qué empresa quiere trabajar</label>
        <select id="empresa" name="empresa" defaultValue={actual}>
          {membresias.map((m) => (
            <option key={m.organizacion_id} value={m.organizacion_id}>
              {m.razon_social}
            </option>
          ))}
        </select>
      </div>
      <button className="boton">Trabajar con esta empresa</button>
    </form>
  );
}
