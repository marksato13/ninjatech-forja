import { spawnSync } from "node:child_process";
import { cpSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";

/** Construye las alternativas de cada profesión y una portada para compararlas. */
const VISTAS = [
  { profesion: "Psicología", contenido: "psicologia", diseno: "carta", nota: "Se lee como una carta. El contacto queda siempre a la vista." },
  { profesion: "Psicología", contenido: "psicologia", diseno: "consulta", nota: "Empieza por lo que le pasa a quien visita." },
  { profesion: "Ingeniería civil", contenido: "ingenieria-civil", diseno: "ficha", nota: "Compara obras en una tabla antes de describirlas." },
  { profesion: "Ingeniería civil", contenido: "ingenieria-civil", diseno: "corte", nota: "Planta las obras por año sobre el corte de un terreno." },
  { profesion: "Arquitectura", contenido: "arquitectura", diseno: "lamina", nota: "Un dibujo grande por proyecto, con su cajetín." },
  { profesion: "Arquitectura", contenido: "arquitectura", diseno: "indice", nota: "Una lista de nombres que se abre sin salir de la página." },
];

const raiz = join(import.meta.dirname, "..");
const destino = join(raiz, "galeria");
rmSync(destino, { recursive: true, force: true });
mkdirSync(destino);

for (const { contenido, diseno } of VISTAS) {
  const env = { ...process.env, CONTENIDO: `contenido/ejemplos/${contenido}.json`, DISENO: diseno, RUTA_BASE: `/${diseno}` };
  const next = join(raiz, "node_modules/next/dist/bin/next");
  const { status, stdout, stderr } = spawnSync(process.execPath, [next, "build"], { cwd: raiz, env, encoding: "utf8" });
  if (status !== 0) throw new Error(`Falló ${diseno}:\n${stdout}\n${stderr}`);
  cpSync(join(raiz, "out"), join(destino, diseno), { recursive: true });
  console.log(`Listo: ${diseno}`);
}

const grupos = [...new Set(VISTAS.map((v) => v.profesion))].map((profesion) => {
  const enlaces = VISTAS.filter((v) => v.profesion === profesion)
    .map((v) => `<li><a href="/${v.diseno}/">${v.diseno[0]?.toUpperCase()}${v.diseno.slice(1)}</a><p>${v.nota}</p></li>`)
    .join("");
  return `<section><h2>${profesion}</h2><ul>${enlaces}</ul></section>`;
});
writeFileSync(
  join(destino, "index.html"),
  `<!doctype html><html lang="es-PE"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="robots" content="noindex"><title>Portafolios por profesión</title>
<style>body{max-width:60rem;margin:auto;padding:3rem 1.25rem;font:1.125rem/1.5 system-ui;color:#1b1c22}section{display:grid;gap:1rem;padding:1.5rem 0;border-top:1px solid}ul{margin:0;padding:0;list-style:none;display:grid;gap:1rem}h2,p{margin:0}a{font-size:1.5rem;color:#1b47a8}@media(min-width:45rem){section{grid-template-columns:1fr 2fr}}</style>
<main><h1>Portafolios por profesión</h1><p>Personas, trabajos y datos ficticios. Cualquier contenido puede usar cualquier diseño.</p>${grupos.join("")}</main></html>\n`,
);
