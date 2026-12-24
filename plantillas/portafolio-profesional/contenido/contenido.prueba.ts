import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { cargar } from "./cargar.ts";
import { contraste, DISENOS, FONDOS } from "./disenos.ts";
import { EsquemaPortafolio, sinVacios } from "./esquema.ts";

const raiz = join(import.meta.dirname, "..");
const ejemplos = readdirSync(join(import.meta.dirname, "ejemplos")).map((f) => `contenido/ejemplos/${f}`);
const valido = () => JSON.parse(readFileSync(join(raiz, "contenido/ejemplos/arquitectura.json"), "utf8"));

test("los ejemplos cumplen el esquema y se declaran ficticios", () => {
  assert.ok(ejemplos.length >= 3);
  for (const archivo of [...ejemplos, "contenido/portafolio.json"]) assert.equal(cargar(archivo, raiz).ejemplo, true, archivo);
});

test("cada diseño: fondo igual al del CSS, texto de 7:1 y acento de 4,5:1", () => {
  for (const diseno of DISENOS) {
    const css = readFileSync(join(raiz, `estilos/${diseno}.css`), "utf8");
    const variable = (nombre: string) => css.match(new RegExp(`--${nombre}: (#[0-9a-f]{6});`))?.[1] ?? assert.fail(`${diseno}: falta --${nombre}`);
    assert.equal(variable("fondo"), FONDOS[diseno]);
    assert.ok(contraste(variable("tinta"), variable("fondo")) >= 7, `${diseno}: tinta`);
    assert.ok(contraste(variable("suave"), variable("fondo")) >= 4.5, `${diseno}: suave`);
    assert.ok(contraste(variable("acento"), variable("fondo")) >= 4.5, `${diseno}: acento`);
  }
});

test("un acento ilegible se rechaza y dice cuánto le falta", () => {
  const r = EsquemaPortafolio.safeParse({ ...valido(), acento: "#ffd54a" });
  assert.match(r.error?.issues[0]?.message ?? "", /necesita 4\.5:1/);
});

test("lo que el editor deja vacío equivale a no ponerlo", () => {
  const d = valido();
  d.acento = "";
  d.persona.foto = null;
  d.redes = [{ nombre: "", url: "" }];
  const r = EsquemaPortafolio.parse(sinVacios(d));
  assert.equal(r.acento, undefined);
  assert.deepEqual(r.redes, []);
});

test("rechaza imagen sin descripción, campos desconocidos y WhatsApp sin código", () => {
  const cambia = (f: (d: ReturnType<typeof valido>) => void) => {
    const d = valido();
    f(d);
    return EsquemaPortafolio.safeParse(d).success;
  };
  assert.equal(cambia(() => {}), true);
  assert.equal(cambia((d) => delete d.trabajos.elementos[0].descripcionImagen), false);
  assert.equal(cambia((d) => (d.testimonios = [])), false);
  assert.equal(cambia((d) => (d.contacto.whatsapp = "900000000")), false);
});
