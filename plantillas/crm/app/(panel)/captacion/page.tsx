import { Estado } from "@forja/panel/componentes/Estado";
import { Campo, Formulario } from "@forja/panel/componentes/Formulario";
import { Retirar } from "@forja/panel/componentes/Retirar";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { dia, momento } from "@forja/panel/formato";
import type { Metadata } from "next";
import { abrirFuente, cerrarFuente } from "@/lib/acciones";
import { fuentes } from "@/lib/datos";

export const metadata: Metadata = { title: "Entradas" };

export default async function Entradas() {
  const todas = await fuentes();
  return (
    <>
      <header className="titulo">
        <h1>Entradas de interesados</h1>
        <p>Cada formulario de su web usa su propio token para dejar aquí a quien escribe.</p>
      </header>
      <section aria-label="Lista de entradas">
        <Tabla
          titulo="Entradas"
          columnas={["Entrada", "Creada", "Último interesado", "Estado", ""]}
          filas={todas.map((f) => ({
            id: f.id,
            celdas: [
              f.nombre,
              dia(f.creada_en),
              f.ultimo_uso ? momento(f.ultimo_uso) : "Ninguno todavía",
              <Estado key="e" tono={f.cerrada ? "neutro" : "correcto"}>
                {f.cerrada ? "Cerrada" : "Abierta"}
              </Estado>,
              f.cerrada ? null : (
                <Retirar
                  key="c"
                  accion={cerrarFuente}
                  id={f.id}
                  que="Cerrar entrada"
                  boton="Cerrar entrada"
                  enCurso="Cerrando…"
                  consecuencia={`El formulario que usa «${f.nombre}» dejará de registrar interesados. No se puede deshacer.`}
                />
              ),
            ],
          }))}
          vacio={<p>Todavía no hay entradas. Mientras tanto, los contactos se registran a mano.</p>}
        />
      </section>
      <section>
        <h2>Crear una entrada</h2>
        <Formulario accion={abrirFuente} boton="Crear entrada" enCurso="Creando…" enfasis="principal">
          <Campo nombre="nombre" etiqueta="Nombre" ayuda="Se verá como origen del contacto. Por ejemplo: Formulario de la web." required minLength={2} maxLength={80} autoComplete="off" />
        </Formulario>
      </section>
    </>
  );
}
