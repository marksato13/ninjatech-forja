import assert from "node:assert/strict";
import { test } from "node:test";
import { destinoSeguro } from "./destino.ts";
import { cuenta, diaCivil, dinero, tamano } from "./formato.ts";
import { crearRenovador, type Resultado } from "./renovacion.ts";

const TOKENS: Resultado = { acceso: "a", refresco: "nuevo", segundos: 900 };

test("diez peticiones a la vez renuevan la sesión una sola vez", async () => {
  let veces = 0;
  const renovar = crearRenovador(async () => {
    veces++;
    await new Promise((r) => setTimeout(r, 10));
    return TOKENS;
  });
  const todas = await Promise.all(Array.from({ length: 10 }, () => renovar("viejo")));
  assert.equal(veces, 1);
  assert.ok(todas.every((t) => t === TOKENS));
  assert.equal(await renovar("viejo"), TOKENS, "una petición rezagada recibe los mismos tokens");
  assert.equal(veces, 1);
});

test("pasada la gracia, el token viejo se vuelve a presentar y el núcleo decide", async () => {
  let veces = 0;
  const renovar = crearRenovador(async () => (veces++, TOKENS), 5);
  await renovar("viejo");
  await new Promise((r) => setTimeout(r, 30));
  await renovar("viejo");
  assert.equal(veces, 2);
});

test("si el servicio no responde no se cierra la sesión y se puede reintentar", async () => {
  let veces = 0;
  const renovar = crearRenovador(async () => {
    if (veces++ === 0) throw new TypeError("sin red");
    return TOKENS;
  });
  assert.equal(await renovar("viejo"), "sin-servicio");
  assert.equal(await renovar("viejo"), TOKENS);
});

test("después de entrar solo se vuelve a páginas propias", () => {
  assert.equal(destinoSeguro("/solicitudes?ver=todas"), "/solicitudes?ver=todas");
  for (const malo of ["https://otro.pe", "//otro.pe", "/\\otro.pe", "/a\\b", "/a b", "javascript:1", "", null, "/entrar", "/activar#x"]) {
    assert.equal(destinoSeguro(malo), "/", String(malo));
  }
});

test("los importes conservan sus céntimos y las fechas su día", () => {
  assert.match(dinero("9999999999.99", "PEN"), /^S\/\s9,999,999,999\.99$/);
  assert.match(diaCivil("2026-12-31"), /31/);
  assert.equal(tamano(10), "1\u00a0KB");
  assert.equal(tamano(1.5 * 1024 ** 2), "1.5\u00a0MB");
  assert.equal(cuenta(1, "solicitud", "solicitudes"), "1 solicitud");
});
