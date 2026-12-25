import { entregarArchivo } from "@forja/panel/archivo";

type Contexto = RouteContext<"/documentos/[id]/versiones/[numero]/archivo">;

export async function GET(_: Request, { params }: Contexto): Promise<Response> {
  const { id, numero } = await params;
  return entregarArchivo(
    `/intranet/documentos/${encodeURIComponent(id)}/versiones/${encodeURIComponent(numero)}/archivo`,
    "/documentos?error=archivo",
  );
}
