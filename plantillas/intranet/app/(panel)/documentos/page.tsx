import { Estado } from "@forja/panel/componentes/Estado";
import { Filtro } from "@forja/panel/componentes/Filtro";
import { Campo, Formulario } from "@forja/panel/componentes/Formulario";
import { numeroDePagina, Paginas } from "@forja/panel/componentes/Paginas";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { dia } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { proponerDocumento } from "@/lib/acciones";
import { documentos, resumen } from "@/lib/datos";

export const metadata: Metadata = { title: "Documentos" };

const VISTAS = [
  { valor: "todos", texto: "Todos", href: "/documentos" },
  { valor: "por_aprobar", texto: "Por aprobar", href: "/documentos?ver=por_aprobar" },
];

export default async function Documentos({ searchParams }: PageProps<"/documentos">) {
  const busqueda = await searchParams;
  const ver = busqueda.ver === "por_aprobar" ? "por_aprobar" : "todos";
  const pagina = numeroDePagina(busqueda.pagina);
  const [r, { filas, hay_mas }] = await Promise.all([resumen(), documentos(ver, pagina)]);
  return (
    <>
      <header className="titulo">
        <h1>Documentos</h1>
        <p>De cada uno se usa la versión vigente. Las demás quedan como historia.</p>
      </header>
      {busqueda.error === "archivo" && (
        <p className="error" role="alert">
          No se pudo descargar el archivo. Puede que ya no esté disponible.
        </p>
      )}
      <section aria-label="Lista de documentos">
        {r.puede("documento:aprobar") && <Filtro nombre="Qué documentos ver" opciones={VISTAS} actual={ver} />}
        <Tabla
          titulo="Documentos"
          columnas={["Documento", "Versión vigente", "Desde", "Pendiente"]}
          filas={filas.map((d) => ({
            id: d.id,
            celdas: [
              <Link key="d" href={`/documentos/${d.id}`}>
                {d.titulo}
              </Link>,
              d.vigente ?? "Ninguna",
              d.vigente_desde && dia(d.vigente_desde),
              d.pendiente && (
                <Estado key="p" tono="aviso">
                  Versión {d.pendiente} espera aprobación
                </Estado>
              ),
            ],
          }))}
          vacio={<p>{ver === "todos" ? "Todavía no hay documentos vigentes." : "Ningún documento espera aprobación."}</p>}
        />
        <Paginas pagina={pagina} hayMas={hay_mas} enlace={(n) => `/documentos?ver=${ver}&pagina=${n}`} />
      </section>
      <section>
        <h2>Proponer un documento</h2>
        <p>Lo verán todos cuando lo apruebe otra persona que administre.</p>
        <Formulario accion={proponerDocumento} boton="Enviar documento" enCurso="Enviando…" enfasis="principal">
          <Campo nombre="titulo" etiqueta="Título" ayuda="El nombre con el que lo buscarán, sin fecha ni versión." required minLength={3} maxLength={200} autoComplete="off" />
          <Campo nombre="archivo" etiqueta="Archivo" ayuda="PDF, Word, Excel, PNG o JPG. Hasta 10 MB." type="file" accept=".pdf,.docx,.xlsx,.png,.jpg,.jpeg" required />
        </Formulario>
      </section>
    </>
  );
}
