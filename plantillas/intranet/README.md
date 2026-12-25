# Plantilla 08 · Intranet

El lugar interno de una empresa: qué hay que decidir, qué documento rige, qué se avisó y
quién es quién. Corresponde al tipo D de la
[arquitectura](https://github.com/marksato13/ninjatech-arquitectura/tree/main/02-ARQUITECTURAS).

**No tiene usuarios ni claves propios.** Se entra con la cuenta de Google Workspace o
Microsoft Entra ID que la empresa ya usa. Si la empresa no tiene una, esta plantilla no le sirve.

## Qué hace

| | Quien trabaja en la empresa | Quien administra |
|---|---|---|
| Trámites | Pide, sigue y aprueba lo que le toca | Además resuelve lo que venció sin respuesta |
| Documentos | Descarga la versión vigente y propone nuevas | Aprueba o rechaza, y retira |
| Comunicados | Lee y confirma los de su área y los generales | Publica y ve quién no ha confirmado |
| Personas | Consulta área, cargo, teléfono y jefe | Completa fichas, cambia roles y quita accesos |
| Buscar | Personas, documentos y comunicados que puede ver | Igual |

- **Nadie aprueba lo suyo**: ni su trámite ni el documento que subió.
- **Rige una sola versión** de cada documento. Lo impide la base, no solo la pantalla.
- Un trámite sin jefe asignado, o con el área vacía, pasa a quien administra.
- No manda correos ni avisos al celular: cada quien ve lo pendiente al entrar.

## Lo que se levanta con cada cliente

Los flujos de [`servicio/src/intranet/flujos.py`](servicio/src/intranet/flujos.py) son un
ejemplo. Antes de presupuestar hay que preguntar, por cada trámite: quién aprueba, en qué
orden, en cuántos días y qué pasa si nadie responde. Es la parte que no se reutiliza.

## Cómo está hecho

```
Navegador ──> Web (Next.js) ──> API (FastAPI) ──> PostgreSQL
    └── entra con ──> Directorio de la empresa <── valida ──┘
```

| Parte | Dónde |
|---|---|
| Páginas y textos | `app/`, `lib/`, `componentes/` |
| Nombre, soporte y colores | `contenido/sitio.json` |
| Entrada con la cuenta de la empresa | `servicio/src/intranet/sso.py` |
| Módulos, tablas y pruebas | `servicio/` |
| Sesión y componentes | [`paquetes/panel`](../../paquetes/panel/) |
| Roles, auditoría y aislamiento | [`nucleo-servicios`](../nucleo-servicios/README.md) |

La primera vez que alguien entra con un correo de la empresa se crea su cuenta, sin
privilegios. Desde entonces se le reconoce por el identificador del directorio y no por el
correo, que puede cambiar de dueño.

## Conectar el directorio

En los dos casos la dirección de vuelta es `https://<intranet>/entrar/volver`. Está
comprobado con un directorio simulado, **no con una cuenta real de Google ni de Microsoft**.

**Microsoft Entra ID**

1. Registre una aplicación web de un solo inquilino y cree un secreto.
2. En la configuración de tokens agregue al token de identidad `email`, `xms_edov` y `auth_time`.
   Sin `xms_edov` nadie entra: Microsoft advierte que el correo solo no es de fiar.
3. `INTRANET_SSO_EMISOR=https://login.microsoftonline.com/<inquilino>/v2.0`

**Google Workspace**

1. Cree un cliente OAuth de tipo aplicación web, con pantalla de consentimiento interna.
2. Active `auth_time` como indica su [documentación](https://developers.google.com/identity/openid-connect/openid-connect#authenticationuriparameters).
3. `INTRANET_SSO_EMISOR=https://accounts.google.com`
4. Google no ofrece pedir la clave otra vez. Para quitar accesos y cambiar roles, active
   `INTRANET_SSO_ACEPTAR_SIN_REPETIR_CLAVE=true` y acorte la sesión en la consola de Google.
   Es más débil que con Microsoft: quien tenga la computadora abierta podría confirmarlo.

## Arranque local con datos ficticios

Requisitos: Node 24, pnpm, Python 3.13, uv y PostgreSQL 16 o superior.

```bash
# 1. API. Los roles y las claves se explican en el README del núcleo.
cd plantillas/intranet/servicio
uv sync
cp .env.example .env                 # y ponga valores propios
uv run --env-file .env alembic upgrade head   # con el rol app_owner
uv run --env-file .env python -m intranet.demo
uv run --env-file .env uvicorn intranet.app:app --port 8100

# 2. Directorio simulado, en otra terminal
cd plantillas/intranet/servicio
uv run uvicorn proveedor:app --app-dir demo --port 8199

# 3. Web, en otra terminal
cd plantillas/intranet
cp .env.example .env.local
pnpm dev -p 3121 -H 127.0.0.1        # abra http://127.0.0.1:3121
```

En el directorio simulado se elige a la persona, sin clave. Elena y Marco administran.

## Instalación real

`python -m intranet.instalar RUC "Razón social" correo "Nombre"` crea la empresa y a quien
administra primero, e imprime `INTRANET_ORGANIZACION_ID`. Se niega si la base ya tiene una.

## Pruebas

```bash
cd plantillas/intranet/servicio
export PGHOST=localhost PGUSER=postgres PGPASSWORD=... CLAVE_OWNER=clave_owner_pruebas CLAVE_APP=clave_app_pruebas
PROYECTO="$PWD" ../../nucleo-servicios/scripts/preparar_bd_pruebas.sh
uv run pytest
```

## Antes de publicarla

- La web y la API van detrás de un proxy inverso con HTTPS. La API y `servicio/demo/` no se exponen.
- **Quien sale de la empresa:** al desactivarlo en el directorio ya no puede entrar, pero una
  sesión abierta dura hasta `NUCLEO_SESION_HORAS_MAXIMAS`. Para cortarla al momento, quítele
  el acceso en Personas.
- «Salir» cierra la intranet, no la cuenta de la empresa en ese navegador.
- El proxy inverso debe escribir `X-Forwarded-For`; de ahí sale la IP de la auditoría.
  Uvicorn necesita `--forwarded-allow-ips` con la dirección de la web.
- La web corre en **un solo proceso**: ver `paquetes/panel/src/renovacion.ts`.
- `INTRANET_CARPETA_ARCHIVOS` necesita copia de seguridad junto con la base. Los archivos no
  se analizan en busca de virus.
- El límite de intentos por IP se pone en el proxy inverso.
- El aviso de privacidad (Ley 29733) lo aporta cada cliente. La plantilla no lo incluye.
