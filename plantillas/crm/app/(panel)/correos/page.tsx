import { Estado } from "@forja/panel/componentes/Estado";
import { Filtro } from "@forja/panel/componentes/Filtro";
import { Formulario } from "@forja/panel/componentes/Formulario";
import { numeroDePagina, Paginas } from "@forja/panel/componentes/Paginas";
import { Tabla } from "@forja/panel/componentes/Tabla";
import { momento } from "@forja/panel/formato";
import type { Metadata } from "next";
import Link from "next/link";
import { resolverEnvio } from "@/lib/acciones";
import { envios, ESTADO_DE_ENVIO } from "@/lib/datos";
import { elegida } from "@/lib/vistas";

export const metadata: Metadata = { title: "Envíos" };

const OPCIONES = [
  { valor: "todos", texto: "Todos" },
  { valor: "fallidos", texto: "No salieron" },
  { valor: "en_espera", texto: "En espera" },
];

export default async function Envios({ searchParams }: PageProps<"/correos">) {
  const busqueda = await searchParams;
  const ver = elegida(busqueda.ver, OPCIONES, "todos");
  const pagina = numeroDePagina(busqueda.pagina);
  const { filas, hay_mas } = await envios(ver, pagina);
  return (
    <>
      <header className="titulo">
        <div>
          <h1>Envíos</h1>
          <p>Correos a contactos y avisos al equipo. Si algo falla por la red, se reintenta solo durante unas 15 horas.</p>
        </div>
        <Filtro nombre="Estado" opciones={OPCIONES.map((o) => ({ ...o, href: `/correos?ver=${o.valor}` }))} actual={ver} />
      </header>
      <section aria-label="Lista de envíos">
        <Tabla
          titulo="Envíos"
          columnas={["Asunto", "Para", "Fecha", "Estado", ""]}
          filas={filas.map((e) => ({
            id: e.id,
            celdas: [
              e.asunto,
              e.contacto_id ? (
                <Link key="c" href={`/contactos/${e.contacto_id}`}>
                  {e.contacto}
                </Link>
              ) : (
                e.destino
              ),
              momento(e.creado_en),
              <div key="e">
                <Estado tono={ESTADO_DE_ENVIO[e.estado].tono}>{ESTADO_DE_ENVIO[e.estado].texto}</Estado>
                {e.ultimo_error && e.estado !== "enviado" && <p className="nota">{e.ultimo_error}</p>}
              </div>,
              e.estado === "fallido" ? (
                <div key="a" className="acciones">
                  <Resolver id={e.id} asunto={e.asunto} que="reintentar" />
                  <Resolver id={e.id} asunto={e.asunto} que="descartar" />
                </div>
              ) : null,
            ],
          }))}
          vacio={<p>{ver === "fallidos" ? "Todo lo que se mandó salió bien." : "No hay envíos en esta vista."}</p>}
        />
        <Paginas pagina={pagina} hayMas={hay_mas} enlace={(n) => `/correos?ver=${ver}&pagina=${n}`} />
      </section>
    </>
  );
}

function Resolver({ id, asunto, que }: { id: string; asunto: string; que: "reintentar" | "descartar" }) {
  const reintenta = que === "reintentar";
  return (
    <Formulario
      accion={resolverEnvio}
      boton={
        <>
          {reintenta ? "Reintentar" : "Descartar"} <span className="oculto">{asunto}</span>
        </>
      }
      enCurso="Guardando…"
    >
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="que" value={que} />
    </Formulario>
  );
}
