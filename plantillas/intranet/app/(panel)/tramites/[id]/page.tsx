import { Estado } from "@forja/panel/componentes/Estado";
import { dia, diaCivil, momento } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { Decision } from "@/componentes/Decision";
import { Retirar } from "@forja/panel/componentes/Retirar";
import { cancelarTramite, decidirTramite } from "@/lib/acciones";
import { estadoDeTramite, tramite } from "@/lib/datos";

type Props = PageProps<"/tramites/[id]">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await tramite((await params).id)).asunto };
}

export default async function DetalleDeTramite({ params }: Props) {
  const t = await tramite((await params).id);
  const estado = estadoDeTramite(t);
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/tramites">Trámites</Link>
          <h1>{t.asunto}</h1>
          <p>
            {t.nombre_flujo}. Lo pidió {t.solicitante} el {dia(t.creado_en)}.
          </p>
          <Estado tono={estado.tono}>{estado.texto}</Estado>
        </div>
      </header>

      <section aria-labelledby="detalle">
        <h2 id="detalle">Detalle</h2>
        <p className="mensaje">{t.detalle}</p>
      </section>

      <section aria-labelledby="pasos">
        <h2 id="pasos">Aprobaciones</h2>
        <ol className="ramas">
          {t.pasos.map((p) => (
            <li key={p.orden}>
              <strong>{p.nombre}</strong>
              <p>
                <EstadoDelPaso paso={p} abierto={t.estado === "en_curso"} />
                <span>{p.decidido_por ?? p.aprueba}</span>
                {p.decidido_en ? (
                  <time dateTime={p.decidido_en}>{momento(p.decidido_en)}</time>
                ) : (
                  t.estado === "en_curso" && p.vence_el && <span>Para el {diaCivil(p.vence_el)}</span>
                )}
              </p>
              {p.comentario && <p className="mensaje">{p.comentario}</p>}
              {p.vencido && <p className="mensaje">Pasó la fecha. Ahora también puede resolverlo quien administra.</p>}
            </li>
          ))}
        </ol>
      </section>

      {t.puede_decidir && (
        <section aria-labelledby="decidir">
          <h2 id="decidir">Le toca decidir</h2>
          <Decision accion={decidirTramite}>
            <input type="hidden" name="id" value={t.id} />
          </Decision>
        </section>
      )}

      {t.puede_cancelar && (
        <Retirar
          accion={cancelarTramite}
          id={t.id}
          que="Ya no lo necesito"
          boton="Cancelar trámite"
          enCurso="Cancelando…"
          consecuencia="Se cierra sin respuesta. Si lo necesita después, tendrá que pedirlo de nuevo."
        />
      )}
    </>
  );
}

type Paso = Awaited<ReturnType<typeof tramite>>["pasos"][number];

function EstadoDelPaso({ paso, abierto }: { paso: Paso; abierto: boolean }) {
  if (paso.decision) return <Estado tono={paso.decision === "aprobado" ? "correcto" : "riesgo"}>{paso.decision === "aprobado" ? "Aprobado" : "Rechazado"}</Estado>;
  if (!abierto) return <Estado tono="neutro">No hizo falta</Estado>;
  if (paso.vencido) return <Estado tono="riesgo">Sin respuesta a tiempo</Estado>;
  return paso.vence_el ? <Estado tono="activo">Espera respuesta</Estado> : <Estado tono="neutro">Después</Estado>;
}
