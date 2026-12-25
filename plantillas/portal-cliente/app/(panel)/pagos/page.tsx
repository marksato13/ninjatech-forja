import { Estado } from "@forja/panel/componentes/Estado";
import { Campo, Formulario, Seleccion } from "@forja/panel/componentes/Formulario";
import { numeroDePagina, Paginas } from "@forja/panel/componentes/Paginas";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { diaCivil, dinero } from "@forja/panel/formato";
import type { Metadata } from "next";
import { Fragment } from "react";
import { anularCobro, crearCobro, marcarPagado } from "@/lib/acciones";
import { clientes, cobros, ESTADO_DE_COBRO, resumen, type Cobro } from "@/lib/datos";

export const metadata: Metadata = { title: "Pagos" };

const abierto = (c: Cobro) => c.estado === "pendiente" || c.estado === "vencido";

export default async function Pagos({ searchParams }: PageProps<"/pagos">) {
  const pagina = numeroDePagina((await searchParams).pagina);
  const [r, { filas, hay_mas }] = await Promise.all([resumen(), cobros("todos", pagina)]);
  const equipo = r.vista === "equipo";
  const opciones = equipo ? await clientes() : [];
  return (
    <>
      <header className="titulo">
        <h1>Pagos</h1>
        <p>
          {equipo
            ? "Registre aquí lo que debe cada cliente. El portal no cobra ni emite comprobantes."
            : "Lo que falta pagar y lo ya pagado. El pago se hace por el medio acordado con el equipo."}
        </p>
      </header>
      <Tabla
        titulo="Pagos"
        columnas={["Concepto", ...(equipo ? ["Cliente"] : []), "Vence", "Estado", "Importe", ...(equipo ? [""] : [])]}
        cifras={[equipo ? 4 : 3]}
        filas={filas.map((c) => ({
          id: c.id,
          celdas: [
            c.concepto,
            ...(equipo ? [c.cliente] : []),
            diaCivil(c.vence_el),
            <Fragment key="e">
              <Estado tono={ESTADO_DE_COBRO[c.estado].tono}>{ESTADO_DE_COBRO[c.estado].texto}</Estado>
              {c.pagado_el && (
                <p className="nota">
                  {diaCivil(c.pagado_el)}
                  {c.referencia && `, ${c.referencia}`}
                </p>
              )}
            </Fragment>,
            dinero(c.importe, c.moneda),
            ...(equipo
              ? [
                  abierto(c) ? (
                    <details key="g">
                      <summary>Actualizar</summary>
                      <Formulario accion={marcarPagado} boton="Registrar pago" enCurso="Registrando…">
                        <input type="hidden" name="id" value={c.id} />
                        <Campo nombre="pagado_el" etiqueta="Fecha del pago" type="date" required />
                        <Campo nombre="referencia" etiqueta="Número de operación (opcional)" maxLength={100} />
                      </Formulario>
                      <p>Si se registró por error, anúlelo. No se puede deshacer.</p>
                      <Formulario accion={anularCobro} boton="Anular cobro" enCurso="Anulando…" enfasis="peligro">
                        <input type="hidden" name="id" value={c.id} />
                      </Formulario>
                    </details>
                  ) : null,
                ]
              : []),
          ],
        }))}
        vacio={<p>{equipo ? "Todavía no hay cobros registrados." : "No hay pagos registrados."}</p>}
      />
      <Paginas pagina={pagina} hayMas={hay_mas} enlace={(n) => `/pagos?pagina=${n}`} />
      {equipo && (
        <section>
          <h2>Registrar un cobro</h2>
          <Formulario accion={crearCobro} boton="Registrar cobro" enCurso="Registrando…" enfasis="principal">
            <Seleccion
              nombre="cliente_id"
              etiqueta="Cliente"
              required
              defaultValue=""
              opciones={[{ valor: "", texto: "Elija un cliente" }, ...opciones.map((c) => ({ valor: c.id, texto: c.razon_social }))]}
            />
            <Campo nombre="concepto" etiqueta="Concepto" required minLength={3} maxLength={200} />
            <Seleccion
              nombre="moneda"
              etiqueta="Moneda"
              defaultValue="PEN"
              opciones={[
                { valor: "PEN", texto: "Soles" },
                { valor: "USD", texto: "Dólares" },
              ]}
            />
            <Campo nombre="importe" etiqueta="Importe" ayuda="Con punto para los céntimos: 1250.50" inputMode="decimal" autoComplete="off" required />
            <Campo nombre="vence_el" etiqueta="Vence el" type="date" required />
          </Formulario>
        </section>
      )}
    </>
  );
}
