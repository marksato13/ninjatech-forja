import { entregarArchivo } from "@forja/panel/archivo";

export async function GET(_: Request, { params }: RouteContext<"/documentos/[id]/archivo">): Promise<Response> {
  const { id } = await params;
  return entregarArchivo(`/portal/documentos/${encodeURIComponent(id)}/archivo`, "/documentos?error=archivo");
}
