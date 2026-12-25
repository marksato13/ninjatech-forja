import { quitarAcceso } from "@forja/panel/acciones/cuenta";
import { Estado, type Tono } from "@forja/panel/componentes/Estado";
import { Campo, Formulario } from "@forja/panel/componentes/Formulario";
import { Tabla } from "@forja/panel/componentes/Tabla";
import type { Metadata } from "next";
import Link from "next/link";
import { invitarPersona } from "@/lib/acciones";
import { cliente, personas, resumen } from "@/lib/datos";

type Props = PageProps<"/clientes/[id]">;

const ACCESO: Record<string, { tono: Tono; texto: string }> = {
  activa: { tono: "correcto", texto: "Con acceso" },
  invitada: { tono: "aviso", texto: "Falta que cree su clave" },
  desactivada: { tono: "neutro", texto: "Sin acceso" },
};

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await cliente((await params).id)).razon_social };
}

export default async function FichaDeCliente({ params }: Props) {
  const { id } = await params;
  const [r, c] = await Promise.all([resumen(), cliente(id)]);
  const gestiona = r.permisos.includes("persona:gestionar");
  const filas = gestiona ? await personas(id) : [];
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/clientes">Clientes</Link>
          <h1>{c.razon_social}</h1>
          <p>RUC {c.ruc}</p>
        </div>
      </header>
      {gestiona ? (
        <>
          <section>
            <h2>Quién entra por este cliente</h2>
            <Tabla
              titulo={`Personas de ${c.razon_social}`}
              columnas={["Persona", "Correo", "Acceso", ""]}
              filas={filas.map((p) => ({
                id: p.membresia_id,
                celdas: [
                  p.nombre,
                  p.correo,
                  <Estado key="e" tono={ACCESO[p.estado]!.tono}>
                    {ACCESO[p.estado]!.texto}
                  </Estado>,
                  p.estado !== "desactivada" ? (
                    <Formulario key="q" accion={quitarAcceso} boton="Quitar acceso" enCurso="Quitando…" enfasis="peligro">
                      <input type="hidden" name="id" value={p.membresia_id} />
                    </Formulario>
                  ) : null,
                ],
              }))}
              vacio={<p>Nadie de este cliente puede entrar todavía.</p>}
            />
          </section>
          <section>
            <h2>Dar acceso a una persona</h2>
            <p>Verá las solicitudes, los documentos y los pagos de {c.razon_social}, y nada de otros clientes.</p>
            <Formulario accion={invitarPersona} boton="Crear invitación" enCurso="Creando…" enfasis="principal">
              <input type="hidden" name="cliente_id" value={c.id} />
              <Campo nombre="nombre" etiqueta="Nombre y apellido" autoComplete="off" required minLength={2} maxLength={200} />
              <Campo nombre="correo" etiqueta="Correo" type="email" autoComplete="off" required />
            </Formulario>
          </section>
        </>
      ) : (
        <p>Solo quien administra puede dar o quitar accesos.</p>
      )}
    </>
  );
}
