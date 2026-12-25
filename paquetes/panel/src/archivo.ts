import "server-only";
import { ErrorDeApi, pedir } from "./api.ts";

const CABECERAS = ["content-type", "content-length", "content-disposition", "x-content-type-options", "cache-control"];

/** El archivo pasa por aquí con la sesión de quien lo pide. No existe una dirección pública. */
export async function entregarArchivo(ruta: string, siFalla: string): Promise<Response> {
  try {
    const r = await pedir(ruta);
    const cabeceras = new Headers();
    for (const nombre of CABECERAS) {
      const valor = r.headers.get(nombre);
      if (valor) cabeceras.set(nombre, valor);
    }
    return new Response(r.body, { headers: cabeceras });
  } catch (error) {
    if (!(error instanceof ErrorDeApi)) throw error;
    return new Response(null, { status: 303, headers: { Location: siFalla } });
  }
}
