import { PaginaActivar } from "@forja/panel/paginas/activar";
import type { Metadata } from "next";
import { sitio } from "@/contenido/cargar";

export const metadata: Metadata = { title: "Crear su clave" };

export default function Pagina() {
  return <PaginaActivar sitio={sitio} />;
}
