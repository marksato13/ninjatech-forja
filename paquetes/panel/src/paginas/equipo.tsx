import { z } from "zod";
import { invitarAlEquipo, quitarAcceso } from "../acciones/cuenta.ts";
import { leer } from "../api.ts";
import { Estado } from "../componentes/Estado.tsx";
import { Campo, Formulario, Seleccion } from "../componentes/Formulario.tsx";
import { Tabla } from "../componentes/Tabla.tsx";
import { sesionActual } from "../sesion.ts";

const Miembros = z.array(
  z.object({ membresia_id: z.string(), usuario_id: z.string(), correo: z.string(), nombre: z.string(), rol: z.string(), estado: z.string() }),
);
const ROL: Record<string, string> = { admin: "Administra", usuario: "Atiende" };

export async function PaginaEquipo() {
  const [yo, todos] = await Promise.all([sesionActual(), leer("/miembros", Miembros)]);
  const equipo = todos.filter((m) => m.rol in ROL);
  return (
    <>
      <header className="titulo">
        <h1>Equipo</h1>
        <p>Quién trabaja con este sistema por parte de {yo.empresa?.razon_social}.</p>
      </header>
      <Tabla
        titulo="Personas del equipo"
        columnas={["Persona", "Correo", "Rol", "Acceso", ""]}
        filas={equipo.map((m) => ({
          id: m.membresia_id,
          celdas: [
            m.nombre,
            m.correo,
            ROL[m.rol],
            m.estado === "activa" ? <Estado tono="correcto">Con acceso</Estado> : <Estado tono="neutro">Sin acceso</Estado>,
            m.estado === "activa" && m.usuario_id !== yo.id ? (
              <Formulario key="quitar" accion={quitarAcceso} boton="Quitar acceso" enCurso="Quitando…" enfasis="peligro">
                <input type="hidden" name="id" value={m.membresia_id} />
              </Formulario>
            ) : null,
          ],
        }))}
        vacio={<p>Todavía no hay nadie en el equipo.</p>}
      />
      <section>
        <h2>Sumar a una persona</h2>
        <Formulario accion={invitarAlEquipo} boton="Crear invitación" enCurso="Creando…" enfasis="principal">
          <Campo nombre="nombre" etiqueta="Nombre y apellido" autoComplete="off" required maxLength={200} />
          <Campo nombre="correo" etiqueta="Correo" type="email" autoComplete="off" required />
          <Seleccion
            nombre="rol"
            etiqueta="Rol"
            defaultValue="usuario"
            opciones={[
              { valor: "usuario", texto: "Atiende: trabaja con los clientes" },
              { valor: "admin", texto: "Administra: además decide quién entra" },
            ]}
          />
        </Formulario>
      </section>
    </>
  );
}
