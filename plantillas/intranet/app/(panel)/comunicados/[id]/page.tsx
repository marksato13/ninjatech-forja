import { Formulario } from "@forja/panel/componentes/Formulario";
import { cuenta, dia } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { Retirar } from "@forja/panel/componentes/Retirar";
import { confirmarLectura, retirarComunicado } from "@/lib/acciones";
import { comunicado, resumen } from "@/lib/datos";

type Props = PageProps<"/comunicados/[id]">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await comunicado((await params).id)).titulo };
}

export default async function DetalleDeComunicado({ params }: Props) {
  const [r, c] = await Promise.all([resumen(), comunicado((await params).id)]);
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/comunicados">Comunicados</Link>
          <h1>{c.titulo}</h1>
          <p>
            Para {c.area ?? "toda la empresa"}. Lo publicó {c.autor} el {dia(c.publicado_en)}.
          </p>
        </div>
      </header>

      <p className="mensaje">{c.texto}</p>

      {c.por_confirmar && (
        <Formulario accion={confirmarLectura} boton="Confirmar lectura" enCurso="Confirmando…" enfasis="principal">
          <input type="hidden" name="id" value={c.id} />
        </Formulario>
      )}

      {c.faltan && (
        <section aria-labelledby="lecturas">
          <h2 id="lecturas">
            {c.faltan.length === 0
              ? "Todos confirmaron"
              : `${cuenta(c.faltan.length, "persona no ha confirmado", "personas no han confirmado")}, de ${c.destinatarios}`}
          </h2>
          {c.faltan.length > 0 && (
            <ul>
              {c.faltan.map((nombre) => (
                <li key={nombre}>{nombre}</li>
              ))}
            </ul>
          )}
        </section>
      )}

      {r.puede("comunicado:publicar") && (
        <Retirar
          accion={retirarComunicado}
          id={c.id}
          que="Retirar este comunicado"
          boton="Retirar comunicado"
          enCurso="Retirando…"
          consecuencia="Dejará de verse para todos. Quien ya lo leyó no recibe ningún aviso."
        />
      )}
    </>
  );
}
