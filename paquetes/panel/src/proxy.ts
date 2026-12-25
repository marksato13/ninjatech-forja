import { NextResponse, type NextRequest } from "next/server";
import { COOKIE, OPCIONES, vidaDelAcceso } from "./cookies.ts";
import { urlDeLaApi } from "./entorno.ts";
import { crearRenovador, type Resultado } from "./renovacion.ts";

const PUBLICAS = ["/entrar", "/activar"];

async function pedirRenovacion(refresco: string): Promise<Resultado> {
  const r = await fetch(urlDeLaApi("/auth/refrescar"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token_refresco: refresco }),
    cache: "no-store",
    signal: AbortSignal.timeout(10_000),
  });
  if (r.status >= 500) return "sin-servicio";
  if (!r.ok) return "rechazada";
  const t = await r.json();
  return { acceso: t.token_acceso, refresco: t.token_refresco, segundos: t.expira_en_segundos };
}

// En globalThis porque el empaquetador puede cargar este módulo más de una vez.
const global = globalThis as typeof globalThis & { __forjaRenovar?: ReturnType<typeof crearRenovador> };
const renovar = (global.__forjaRenovar ??= crearRenovador(pedirRenovacion));

function politicaDeContenido(nonce: string): string {
  const desarrollo = process.env.NODE_ENV === "development" ? " 'unsafe-eval'" : "";
  return [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${desarrollo}`,
    `style-src 'self' ${desarrollo ? "'unsafe-inline'" : `'nonce-${nonce}'`}`,
    // Solo atributos: los colores de la marca van en el style del elemento html.
    "style-src-attr 'unsafe-inline'",
    "img-src 'self' data:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}

/**
 * Se ejecuta antes de cada página: renueva la sesión si hace falta y manda a la entrada
 * a quien no la tiene. No decide permisos: eso lo hace la API en cada petición.
 */
export async function proxy(peticion: NextRequest): Promise<NextResponse> {
  const { pathname, search } = peticion.nextUrl;
  const publica = PUBLICAS.some((p) => pathname === p || pathname.startsWith(`${p}/`));
  const refresco = peticion.cookies.get(COOKIE.refresco)?.value;
  let resultado: Resultado | null = null;

  if (!publica && !peticion.cookies.has(COOKIE.acceso)) {
    resultado = refresco ? await renovar(refresco) : "rechazada";
    if (resultado === "sin-servicio") {
      return new NextResponse("El servicio no responde. Vuelva a intentarlo en unos minutos.", {
        status: 503,
        headers: { "Content-Type": "text/plain; charset=utf-8", "Retry-After": "60" },
      });
    }
    // Una acción de servidor no puede seguir esta redirección: la hace ella misma.
    if (resultado === "rechazada" && !peticion.headers.has("next-action")) {
      const entrada = new URL("/entrar", peticion.url);
      if (peticion.method === "GET" && pathname !== "/") entrada.searchParams.set("volver", pathname + search);
      const r = NextResponse.redirect(entrada, 303);
      r.cookies.set(COOKIE.refresco, "", { ...OPCIONES, maxAge: 0 });
      return r;
    }
  }

  const nuevos = resultado !== null && typeof resultado === "object" ? resultado : null;
  if (nuevos) {
    // La página que se va a dibujar ya debe ver los tokens nuevos.
    peticion.cookies.set(COOKIE.acceso, nuevos.acceso);
    peticion.cookies.set(COOKIE.refresco, nuevos.refresco);
  }
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");
  const politica = politicaDeContenido(nonce);
  const cabeceras = new Headers(peticion.headers);
  cabeceras.set("Content-Security-Policy", politica);

  const respuesta = NextResponse.next({ request: { headers: cabeceras } });
  respuesta.headers.set("Content-Security-Policy", politica);
  respuesta.headers.set("X-Content-Type-Options", "nosniff");
  respuesta.headers.set("Referrer-Policy", "same-origin");
  if (nuevos) {
    respuesta.cookies.set(COOKIE.acceso, nuevos.acceso, { ...OPCIONES, maxAge: vidaDelAcceso(nuevos.segundos) });
    respuesta.cookies.set(COOKIE.refresco, nuevos.refresco, OPCIONES);
  }
  return respuesta;
}
