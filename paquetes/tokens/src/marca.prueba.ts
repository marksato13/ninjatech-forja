import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { contraste, FONDO, problemasDeMarca, variablesDeMarca } from "./marca.ts";

const css = readFileSync(new URL("./tokens.css", import.meta.url), "utf8");
const variable = (nombre: string): string => {
  const valor = css.match(new RegExp(`--color-${nombre}: (#[0-9a-f]{6});`))?.[1];
  assert.ok(valor, `falta --color-${nombre} en tokens.css`);
  return valor;
};

test("la fórmula da los extremos de WCAG", () => {
  assert.equal(contraste("#000000", "#ffffff"), 21);
  assert.equal(contraste("#ffffff", "#ffffff"), 1);
});

test("los colores por defecto cumplen lo que promete DESIGN.md", () => {
  assert.equal(variable("fondo"), FONDO);
  for (const fondo of [variable("fondo"), variable("superficie")]) {
    assert.ok(contraste(variable("tinta"), fondo) >= 10);
    assert.ok(contraste(variable("tinta-suave"), fondo) >= 4.5);
    assert.ok(contraste(variable("acento"), fondo) >= 4.5);
    assert.ok(contraste(variable("borde"), fondo) >= 3);
    for (const estado of ["correcto", "aviso", "riesgo"]) assert.ok(contraste(variable(estado), fondo) >= 4.5, estado);
  }
  assert.ok(contraste(variable("sobre-oscuro"), variable("acento")) >= 4.5);
  assert.ok(contraste(variable("sobre-oscuro"), variable("tinta")) >= 4.5);
});

test("una marca legible pasa y sustituye solo sus variables", () => {
  const marca = { acento: "#9a3412", tinta: "#1c1917" };
  assert.deepEqual(problemasDeMarca(marca), []);
  assert.deepEqual(Object.keys(variablesDeMarca(marca)), ["--color-acento", "--color-tinta", "--color-tinta-suave"]);
  assert.deepEqual(variablesDeMarca({}), {});
});

test("un acento o una tinta claros se rechazan con su medida", () => {
  const [acento, tinta, ...resto] = problemasDeMarca({ acento: "#ff7800", tinta: "#64748b" });
  assert.match(acento ?? "", /El acento #ff7800 .* necesita 4\.5:1/);
  assert.match(tinta ?? "", /La tinta #64748b .* necesita 10:1/);
  assert.equal(resto.length, 0);
});

test("todo gris admitido como tinta da un texto suave legible", () => {
  for (let v = 0; v < 256; v++) {
    const tinta = `#${v.toString(16).padStart(2, "0").repeat(3)}`;
    if (problemasDeMarca({ tinta }).length > 0) continue;
    const suave = variablesDeMarca({ tinta })["--color-tinta-suave"];
    assert.ok(suave && contraste(suave, FONDO) >= 4.5, `${tinta} da ${suave}`);
  }
});
