import { Campo, Seleccion } from "@forja/panel/componentes/Formulario";
import type { Ficha } from "@/lib/datos";

/** Los campos de una oportunidad, para crearla y para cambiarla. */
export function DatosDeVenta({ de }: { de?: Ficha }) {
  return (
    <>
      <Campo nombre="titulo" etiqueta="Qué se vende" defaultValue={de?.titulo} required minLength={3} maxLength={160} autoComplete="off" />
      <Campo nombre="importe" etiqueta="Importe (opcional)" ayuda="Solo números y punto decimal: 1250.50" defaultValue={de?.importe ?? ""} inputMode="decimal" autoComplete="off" />
      <Seleccion
        nombre="moneda"
        etiqueta="Moneda"
        defaultValue={de?.moneda ?? "PEN"}
        opciones={[
          { valor: "PEN", texto: "Soles" },
          { valor: "USD", texto: "Dólares" },
        ]}
      />
      <Campo nombre="cierre_previsto" etiqueta="Cuándo se espera cerrar (opcional)" type="date" defaultValue={de?.cierre_previsto ?? ""} />
    </>
  );
}
