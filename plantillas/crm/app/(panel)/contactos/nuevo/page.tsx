import { Campo, Formulario } from "@forja/panel/componentes/Formulario";
import type { Metadata } from "next";
import Link from "next/link";
import { DatosDeContacto } from "@/componentes/DatosDeContacto";
import { crearContacto } from "@/lib/acciones";

export const metadata: Metadata = { title: "Registrar contacto" };

export default function ContactoNuevo() {
  return (
    <>
      <header className="titulo">
        <div>
          <Link href="/contactos">Contactos</Link>
          <h1>Registrar contacto</h1>
          <p>Después podrá abrirle una oportunidad de venta.</p>
        </div>
      </header>
      <Formulario accion={crearContacto} boton="Registrar contacto" enCurso="Registrando…" enfasis="principal">
        <DatosDeContacto />
        <Campo nombre="origen" etiqueta="De dónde llegó" ayuda="Por ejemplo: llamada, feria o recomendación." required minLength={2} maxLength={80} autoComplete="off" />
      </Formulario>
    </>
  );
}
