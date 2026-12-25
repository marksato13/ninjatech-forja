import { Campo } from "@forja/panel/componentes/Formulario";

type Datos = { nombre: string; empresa: string | null; correo: string | null; telefono: string | null };

/** Los campos de un contacto, para registrarlo y para cambiarlo. */
export function DatosDeContacto({ de }: { de?: Datos }) {
  return (
    <>
      <Campo nombre="nombre" etiqueta="Nombre y apellido" defaultValue={de?.nombre} required minLength={2} maxLength={200} autoComplete="off" />
      <Campo nombre="empresa" etiqueta="Empresa (opcional)" defaultValue={de?.empresa ?? ""} maxLength={200} autoComplete="off" />
      <Campo nombre="correo" etiqueta="Correo" ayuda="Correo o teléfono: hace falta al menos uno." type="email" defaultValue={de?.correo ?? ""} autoComplete="off" />
      <Campo nombre="telefono" etiqueta="Teléfono" type="tel" defaultValue={de?.telefono ?? ""} maxLength={40} autoComplete="off" />
    </>
  );
}
