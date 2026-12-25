import { Campo, Formulario, Seleccion } from "@forja/panel/componentes/Formulario";
import { numeroDePagina, Paginas } from "@forja/panel/componentes/Paginas";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { dia, tamano } from "@forja/panel/formato";
import type { Metadata } from "next";
import { retirarDocumento, subirDocumento } from "@/lib/acciones";
import { clientes, documentos, resumen } from "@/lib/datos";

export const metadata: Metadata = { title: "Documentos" };

export default async function Documentos({ searchParams }: PageProps<"/documentos">) {
  const busqueda = await searchParams;
  const pagina = numeroDePagina(busqueda.pagina);
  const [r, { filas, hay_mas }] = await Promise.all([resumen(), documentos(pagina)]);
  const equipo = r.vista === "equipo";
  const opciones = equipo ? await clientes() : [];
  return (
    <>
      <header className="titulo">
        <h1>Documentos</h1>
        <p>{equipo ? "Lo que cada cliente puede descargar. Nadie más lo ve." : "Contratos, informes y manuales de su servicio."}</p>
      </header>
      {busqueda.error === "archivo" && (
        <p className="error" role="alert">
          No se pudo descargar el archivo. Puede que ya no esté disponible.
        </p>
      )}
      <Tabla
        titulo="Documentos"
        columnas={["Documento", ...(equipo ? ["Cliente"] : []), "Fecha", "Tamaño", ...(equipo ? [""] : [])]}
        cifras={[equipo ? 3 : 2]}
        filas={filas.map((d) => ({
          id: d.id,
          celdas: [
            // Enlace normal: Link intentaría cargar el archivo por adelantado.
            <a key="d" href={`/documentos/${d.id}/archivo`}>
              {d.nombre}
            </a>,
            ...(equipo ? [d.cliente] : []),
            dia(d.creado_en),
            tamano(d.tamano),
            ...(equipo
              ? [
                  <details key="r">
                    <summary>Retirar</summary>
                    <p>El cliente dejará de verlo.</p>
                    <Formulario accion={retirarDocumento} boton="Retirar documento" enCurso="Retirando…" enfasis="peligro">
                      <input type="hidden" name="id" value={d.id} />
                    </Formulario>
                  </details>,
                ]
              : []),
          ],
        }))}
        vacio={<p>{equipo ? "Todavía no se ha subido ningún documento." : "Todavía no hay documentos. Cuando el equipo suba uno, lo verá aquí."}</p>}
      />
      <Paginas pagina={pagina} hayMas={hay_mas} enlace={(n) => `/documentos?pagina=${n}`} />
      {equipo && (
        <section>
          <h2>Subir un documento</h2>
          <Formulario accion={subirDocumento} boton="Subir documento" enCurso="Subiendo…" enfasis="principal">
            <Seleccion
              nombre="cliente_id"
              etiqueta="Cliente"
              required
              defaultValue=""
              opciones={[{ valor: "", texto: "Elija un cliente" }, ...opciones.map((c) => ({ valor: c.id, texto: c.razon_social }))]}
            />
            <Campo nombre="archivo" etiqueta="Archivo" ayuda="PDF, Word, Excel, PNG o JPG. Hasta 10 MB." type="file" accept=".pdf,.docx,.xlsx,.png,.jpg,.jpeg" required />
          </Formulario>
        </section>
      )}
    </>
  );
}
