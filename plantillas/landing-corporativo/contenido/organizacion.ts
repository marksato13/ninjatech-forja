import type { Sitio } from "./esquema";

/**
 * Datos de la empresa para buscadores (schema.org), listos para un `<script>`.
 * Solo sale lo que declara `sitio.json`: ningún campo se inventa.
 */
export function organizacionJsonLd({ marca, contacto, seo, pie }: Sitio): string {
  const datos = {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: marca.nombre,
    legalName: pie.razonSocial,
    description: seo.descripcion,
    url: new URL("/", seo.url).href,
    logo: marca.logotipo && new URL(marca.logotipo.ruta, seo.url).href,
    email: contacto.correo,
    telephone: contacto.telefono,
    taxID: contacto.identificacionFiscal,
    address:
      contacto.direccion || contacto.ciudad
        ? { "@type": "PostalAddress", streetAddress: contacto.direccion, addressLocality: contacto.ciudad }
        : undefined,
    sameAs: pie.redes.length > 0 ? pie.redes.map((red) => red.url) : undefined,
  };
  // JSON.stringify omite los campos sin valor. Escapar «<» impide que un texto cierre el script.
  return JSON.stringify(datos).replace(/</g, "\\u003c");
}
