import { Estado } from "@forja/panel/componentes/Estado";
import { Campo, Formulario } from "@forja/panel/componentes/Formulario";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { dia, tamano } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { Decision } from "@/componentes/Decision";
import { Retirar } from "@forja/panel/componentes/Retirar";
import { resolverVersion, retirarDocumento, subirVersion } from "@/lib/acciones";
import { documento, ESTADO_DE_VERSION, resumen } from "@/lib/datos";

type Props = PageProps<"/documentos/[id]">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await documento((await params).id)).titulo };
}

export default async function DetalleDeDocumento({ params }: Props) {
  const [r, d] = await Promise.all([resumen(), documento((await params).id)]);
  const vigente = d.versiones.find((v) => v.estado === "vigente");
  const pendiente = d.versiones.find((v) => v.estado === "pendiente");
  const archivo = (numero: number) => `/documentos/${d.id}/versiones/${numero}/archivo`;
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/documentos">Documentos</Link>
          <h1>{d.titulo}</h1>
          <p>
            {vigente?.resuelta_en
              ? `Rige la versión ${vigente.numero} desde el ${dia(vigente.resuelta_en)}. La aprobó ${vigente.resuelta_por}.`
              : "Todavía no rige: falta que aprueben su primera versión."}
          </p>
        </div>
        {vigente && (
          // Enlace normal: Link intentaría cargar el archivo por adelantado.
          <a className="boton" data-enfasis="principal" href={archivo(vigente.numero)}>
            Descargar la versión vigente
          </a>
        )}
      </header>

      {pendiente?.puede_resolver && (
        <section aria-labelledby="resolver">
          <h2 id="resolver">La versión {pendiente.numero} espera su aprobación</h2>
          <p>
            La subió {pendiente.subida_por}. <a href={archivo(pendiente.numero)}>Descargarla para revisarla</a>
          </p>
          <Decision accion={resolverVersion}>
            <input type="hidden" name="id" value={d.id} />
            <input type="hidden" name="numero" value={pendiente.numero} />
          </Decision>
        </section>
      )}

      <section aria-labelledby="versiones">
        <h2 id="versiones">Versiones</h2>
        <Tabla
          titulo="Versiones del documento"
          columnas={["Versión", "Estado", "La subió", "La resolvió", "Comentario", "Tamaño"]}
          cifras={[5]}
          filas={d.versiones.map((v) => ({
            id: String(v.numero),
            celdas: [
              <a key="v" href={archivo(v.numero)}>
                Versión {v.numero}
              </a>,
              <Estado key="e" tono={ESTADO_DE_VERSION[v.estado].tono}>
                {ESTADO_DE_VERSION[v.estado].texto}
              </Estado>,
              `${v.subida_por}, ${dia(v.subida_en)}`,
              v.resuelta_en && `${v.resuelta_por}, ${dia(v.resuelta_en)}`,
              v.motivo,
              tamano(v.tamano),
            ],
          }))}
          vacio={<p>No hay versiones.</p>}
        />
      </section>

      {!pendiente && (
        <section aria-labelledby="nueva">
          <h2 id="nueva">Subir una versión nueva</h2>
          <p>{vigente ? `La versión ${vigente.numero} sigue rigiendo hasta que aprueben la nueva.` : "Regirá cuando la aprueben."}</p>
          <Formulario accion={subirVersion} boton="Enviar versión" enCurso="Enviando…">
            <input type="hidden" name="id" value={d.id} />
            <Campo nombre="archivo" etiqueta="Archivo" ayuda="PDF, Word, Excel, PNG o JPG. Hasta 10 MB." type="file" accept=".pdf,.docx,.xlsx,.png,.jpg,.jpeg" required />
          </Formulario>
        </section>
      )}

      {r.puede("documento:aprobar") && (
        <Retirar
          accion={retirarDocumento}
          id={d.id}
          que="Retirar este documento"
          boton="Retirar documento"
          enCurso="Retirando…"
          consecuencia="Nadie lo verá más en la intranet. Sus versiones se conservan en el servidor."
        />
      )}
    </>
  );
}
