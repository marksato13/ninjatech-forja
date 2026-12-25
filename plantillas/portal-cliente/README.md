# Plantilla 04 · Portal de cliente

Una empresa de servicios le da a cada cliente un lugar donde ver **lo suyo**: qué pidió,
qué documentos tiene y qué debe. Corresponde al tipo C de la
[arquitectura](https://github.com/marksato13/ninjatech-arquitectura/tree/main/02-ARQUITECTURAS).

## Qué hace

| | La persona cliente | El equipo | Quien administra |
|---|---|---|---|
| Solicitudes | Pide ayuda, responde y ve el estado | Atiende y cambia el estado | Igual |
| Documentos | Descarga los suyos | Sube y retira | Igual |
| Pagos | Ve qué debe y qué pagó | Registra cobros y pagos | Igual |
| Clientes | No los ve | Registra | Además da y quita accesos |
| Equipo | No lo ve | No lo ve | Invita y quita accesos |

No cobra en línea, no emite comprobantes y no manda correos. El enlace de invitación se
copia y se envía a mano.

## Cómo está hecho

```
Navegador ── cookies que no puede leer ──> Web (Next.js) ──> API (FastAPI) ──> PostgreSQL
```

| Parte | Dónde |
|---|---|
| Páginas y textos | `app/`, `lib/` |
| Nombre, soporte y colores | `contenido/sitio.json` |
| API, tablas y pruebas | `servicio/` |
| Sesión, entrada y componentes | [`paquetes/panel`](../../paquetes/panel/) |
| Usuarios, MFA, roles y auditoría | [`nucleo-servicios`](../nucleo-servicios/README.md) |

- **Un cliente no ve lo de otro.** Lo impide la base, no el código de cada página: toda
  tabla lleva una política por empresa y otra por cliente. Lo ajeno responde 404.
- **Los tokens no llegan al JavaScript** del navegador. La web los guarda en cookies
  `__Host-` y los renueva antes de cada página.
- **Los archivos no tienen dirección pública.** Cada descarga comprueba la sesión y queda
  en auditoría. Se admiten PDF, Word, Excel, PNG y JPG de hasta 10 MB, y se revisa que el
  contenido corresponda a la extensión. No se analizan en busca de virus.
- **Los importes son decimales exactos** y «vencido» se calcula con la fecha de Perú.

## Arranque local con datos ficticios

Requisitos: Node 24, pnpm, Python 3.13, uv y PostgreSQL 16 o superior.

```bash
# 1. API. Los roles y las claves se explican en el README del núcleo.
cd plantillas/portal-cliente/servicio
uv sync
cp .env.example .env                 # y ponga valores propios
uv run --env-file .env alembic upgrade head   # con el rol app_owner
uv run python -m portal.demo         # datos ficticios; imprime la clave una vez
uv run uvicorn portal.app:app --port 8000

# 2. Web, en otra terminal
cd plantillas/portal-cliente
cp .env.example .env.local
pnpm dev
```

`portal.demo` se niega a correr si la base ya tiene empresas. Al entrar por primera vez,
cada cuenta registra un código en una aplicación de autenticación.

## Pruebas

```bash
cd plantillas/portal-cliente/servicio
export PGHOST=localhost PGUSER=postgres PGPASSWORD=... CLAVE_OWNER=clave_owner_pruebas CLAVE_APP=clave_app_pruebas
PROYECTO="$PWD" ../../nucleo-servicios/scripts/preparar_bd_pruebas.sh
uv run pytest
```

## Antes de publicarlo

- La web y la API van detrás de un proxy inverso con HTTPS. La API no se expone.
- El proxy inverso debe escribir `X-Forwarded-For`; de ahí sale la IP de la auditoría.
  Uvicorn necesita `--forwarded-allow-ips` con la dirección de la web.
- La web corre en **un solo proceso**. Con varios hace falta afinidad de sesión o mover el
  registro de renovaciones a Redis: ver `paquetes/panel/src/renovacion.ts`.
- `PORTAL_CARPETA_ARCHIVOS` necesita copia de seguridad junto con la base.
- El freno de intentos es por cuenta. El límite por IP se pone en el proxy inverso.
- El aviso de privacidad (Ley 29733) lo aporta cada cliente. La plantilla no lo incluye.
