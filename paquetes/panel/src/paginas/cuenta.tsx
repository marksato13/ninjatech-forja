import { z } from "zod";
import { cambiarClave, cerrarSesion } from "../acciones/cuenta.ts";
import { leer } from "../api.ts";
import { ElegirEmpresa } from "../componentes/ElegirEmpresa.tsx";
import { Campo, Formulario } from "../componentes/Formulario.tsx";
import { Tabla } from "../componentes/Tabla.tsx";
import { ENTRADA_UNICA } from "../entorno.ts";
import { momento } from "../formato.ts";
import { sesionActual } from "../sesion.ts";

const Sesiones = z.array(z.object({ id: z.string(), creada_en: z.string(), ultima_actividad: z.string(), actual: z.boolean() }));

export async function PaginaCuenta() {
  const [yo, sesiones] = await Promise.all([sesionActual(), leer("/auth/sesiones", Sesiones)]);
  return (
    <>
      <header className="titulo">
        <h1>Su cuenta</h1>
        <p>
          {yo.nombre}, {yo.correo}
        </p>
      </header>

      {yo.membresias.length > 1 && (
        <section>
          <h2>Empresa</h2>
          <ElegirEmpresa membresias={yo.membresias} actual={yo.empresa?.organizacion_id} />
        </section>
      )}

      <section>
        <h2>Sesiones abiertas</h2>
        <p>Si no reconoce una, ciérrela y cambie {ENTRADA_UNICA ? "la clave de su cuenta de la empresa" : "su clave"}.</p>
        <Tabla
          titulo="Sesiones abiertas"
          columnas={["Entró", "Última actividad", ""]}
          filas={sesiones.map((s) => ({
            id: s.id,
            celdas: [
              momento(s.creada_en),
              momento(s.ultima_actividad),
              s.actual ? (
                "Es esta"
              ) : (
                <Formulario key="cerrar" accion={cerrarSesion} boton="Cerrar sesión" enCurso="Cerrando…">
                  <input type="hidden" name="id" value={s.id} />
                </Formulario>
              ),
            ],
          }))}
          vacio={<p>No hay otras sesiones.</p>}
        />
      </section>

      {!ENTRADA_UNICA && (
      <section>
        <h2>Cambiar la clave</h2>
        <Formulario accion={cambiarClave} boton="Cambiar clave" enCurso="Cambiando…">
          <Campo nombre="clave_nueva" etiqueta="Clave nueva" ayuda="12 caracteres o más. Una frase es más fácil de recordar." type="password" autoComplete="new-password" minLength={12} maxLength={128} required />
        </Formulario>
      </section>
      )}
    </>
  );
}
