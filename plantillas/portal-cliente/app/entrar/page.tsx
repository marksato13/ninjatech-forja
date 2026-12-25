import { PaginaEntrar } from "@forja/panel/paginas/entrar";
import type { Metadata } from "next";
import { sitio } from "@/contenido/cargar";

export const metadata: Metadata = { title: "Entrar" };

export default function Pagina({ searchParams }: PageProps<"/entrar">) {
  return <PaginaEntrar sitio={sitio} searchParams={searchParams} />;
}
