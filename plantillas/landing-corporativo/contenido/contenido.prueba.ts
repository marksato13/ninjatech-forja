import assert from "node:assert/strict";
import { test } from "node:test";
import type { Sitio } from "./esquema.ts";
import { organizacionJsonLd } from "./organizacion.ts";
import { rucValido } from "./ruc.ts";

const minimo: Sitio = {
  marca: { nombre: "Empresa Ficticia", descriptor: "Ejemplo", colores: {} },
  contacto: { correo: "hola@ejemplo.test" },
  seo: { titulo: "Ejemplo", descripcion: "Descripción", url: "https://ejemplo.test", idioma: "es-PE" },
  navegacion: [],
  portada: [],
  pie: { enlaces: [], redes: [] },
};

test("RUC: acepta los tres casos del dígito verificador", () => {
  for (const ruc of ["20123456786", "20000000010", "20000000061"]) assert.equal(rucValido(ruc), true, ruc);
});

test("RUC: rechaza dígito, prefijo, largo y letras incorrectos", () => {
  for (const ruc of ["20123456789", "30123456786", "2012345678", "201234567860", "2012345678a", ""]) {
    assert.equal(rucValido(ruc), false, ruc);
  }
});

test("datos de la empresa: lo que falta no se publica", () => {
  assert.deepEqual(JSON.parse(organizacionJsonLd(minimo)), {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: "Empresa Ficticia",
    description: "Descripción",
    url: "https://ejemplo.test/",
    email: "hola@ejemplo.test",
  });
});

test("datos de la empresa: lo declarado sale completo", () => {
  const datos = JSON.parse(
    organizacionJsonLd({
      ...minimo,
      marca: { ...minimo.marca, logotipo: { ruta: "/logotipo.svg", ancho: 10, alto: 10 } },
      contacto: { ...minimo.contacto, telefono: "+51 1 000 0000", ciudad: "Lima", identificacionFiscal: "20123456786" },
      pie: { ...minimo.pie, razonSocial: "Ficticia S.A.C.", redes: [{ red: "Red", url: "https://red.test/x" }] },
    }),
  );
  assert.equal(datos.logo, "https://ejemplo.test/logotipo.svg");
  assert.equal(datos.legalName, "Ficticia S.A.C.");
  assert.equal(datos.telephone, "+51 1 000 0000");
  assert.equal(datos.taxID, "20123456786");
  assert.deepEqual(datos.address, { "@type": "PostalAddress", addressLocality: "Lima" });
  assert.deepEqual(datos.sameAs, ["https://red.test/x"]);
});

test("datos de la empresa: un texto no puede cerrar el script", () => {
  const nombre = "</script><b>";
  const salida = organizacionJsonLd({ ...minimo, marca: { ...minimo.marca, nombre } });
  assert.ok(!salida.includes("<"));
  assert.equal(JSON.parse(salida).name, nombre);
});
