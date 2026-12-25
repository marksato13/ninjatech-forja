import { desdeCualquierPagina, sitio } from "@/contenido/cargar";

const soloDigitos = (numero: string) => numero.replace(/\D/g, "");

export function Pie() {
  const { contacto, marca, pie } = sitio;
  const lugar = [contacto.direccion, contacto.ciudad].filter(Boolean).join(", ");

  return (
    <footer className="pie">
      <div className="contenedor">
        <address>
          <strong>{pie.razonSocial ?? marca.nombre}</strong>
          {contacto.identificacionFiscal && <span>RUC {contacto.identificacionFiscal}</span>}
          {lugar && <span>{lugar}</span>}
          <a href={`mailto:${contacto.correo}`}>{contacto.correo}</a>
          {contacto.telefono && <a href={`tel:${contacto.telefono.replace(/[^\d+]/g, "")}`}>{contacto.telefono}</a>}
          {contacto.whatsapp && (
            <a href={`https://wa.me/${soloDigitos(contacto.whatsapp)}`}>WhatsApp {contacto.whatsapp}</a>
          )}
        </address>
        {(pie.enlaces.length > 0 || pie.redes.length > 0) && (
          <nav aria-label="Pie de página">
            <ul>
              {pie.enlaces.map((elemento) => (
                <li key={elemento.destino}>
                  <a href={desdeCualquierPagina(elemento.destino)}>{elemento.etiqueta}</a>
                </li>
              ))}
              {pie.redes.map((red) => (
                <li key={red.url}>
                  <a href={red.url}>{red.red}</a>
                </li>
              ))}
            </ul>
          </nav>
        )}
      </div>
    </footer>
  );
}
