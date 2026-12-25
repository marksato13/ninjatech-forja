import { Campo, Formulario } from "@forja/panel/componentes/Formulario";
import { Tabla } from "@forja/panel/componentes/Tabla";
import type { Metadata } from "next";
import Link from "next/link";
import { crearCliente } from "@/lib/acciones";
import { clientes } from "@/lib/datos";

export const metadata: Metadata = { title: "Clientes" };

export default async function Clientes() {
  const filas = await clientes();
  return (
    <>
      <header className="titulo">
        <h1>Clientes</h1>
      </header>
      <Tabla
        titulo="Clientes"
        columnas={["Razón social", "RUC"]}
        filas={filas.map((c) => ({
          id: c.id,
          celdas: [
            <Link key="c" href={`/clientes/${c.id}`}>
              {c.razon_social}
            </Link>,
            c.ruc,
          ],
        }))}
        vacio={<p>Todavía no hay clientes. Registre el primero para invitar a sus personas.</p>}
      />
      <section>
        <h2>Registrar un cliente</h2>
        <Formulario accion={crearCliente} boton="Registrar cliente" enCurso="Registrando…" enfasis="principal">
          <Campo nombre="razon_social" etiqueta="Razón social" autoComplete="off" required minLength={2} maxLength={200} />
          <Campo nombre="ruc" etiqueta="RUC" ayuda="11 números" inputMode="numeric" autoComplete="off" required maxLength={11} />
        </Formulario>
      </section>
    </>
  );
}
