import type { ComponentType } from "react";
import { Carta } from "@/componentes/Carta";
import { Consulta } from "@/componentes/Consulta";
import { Corte } from "@/componentes/Corte";
import { Ficha } from "@/componentes/Ficha";
import { Indice } from "@/componentes/Indice";
import { Lamina } from "@/componentes/Lamina";
import type { Diseno } from "@/contenido/disenos";
import type { Portafolio } from "@/contenido/esquema";
import { sitio } from "@/contenido/sitio";

const DISENOS: Record<Diseno, ComponentType<{ p: Portafolio }>> = {
  carta: Carta,
  consulta: Consulta,
  ficha: Ficha,
  corte: Corte,
  lamina: Lamina,
  indice: Indice,
};

export default function Pagina() {
  const Diseno = DISENOS[sitio.diseno];
  const { persona, seo, redes } = sitio;
  const datos = {
    "@context": "https://schema.org",
    "@type": "Person",
    name: persona.nombre,
    jobTitle: persona.profesion,
    description: seo.descripcion,
    url: seo.url,
    sameAs: redes.length > 0 ? redes.map((r) => r.url) : undefined,
  };
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(datos).replace(/</g, "\\u003c") }} />
      <Diseno p={sitio} />
    </>
  );
}
