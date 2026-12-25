# Plantilla 09 · CRM

A quién hay que llamar hoy, en qué va cada venta y qué se habló con cada persona.
Corresponde al tipo E de la
[arquitectura](https://github.com/marksato13/ninjatech-arquitectura/tree/main/02-ARQUITECTURAS).

## Qué hace

| | Quien vende | Quien administra |
|---|---|---|
| Embudo | Ve todas las ventas, las mueve, cierra y reabre | Además reparte quién lleva cada una |
| Contactos | Registra, busca, anota llamadas y reuniones, y escribe correos | Además puede volver a permitir correos a quien los rechazó |
| Tareas | Recibe la que toca en cada etapa y agrega las suyas | Igual |
| Envíos | Ve qué salió y reintenta o descarta lo que falló | Igual |
| Entradas | | Crea y cierra los tokens de los formularios de la web |

- Al cambiar de etapa se crea la tarea que sigue. Al cerrar, se anulan las pendientes.
- Un interesado que ya existe no se duplica: lo que escribe se suma a su historia.
- Si dos personas mueven la misma venta, la segunda recibe un aviso y no pisa a la primera.
- Una venta de alguien que perdió el acceso vuelve a «Sin responsable».
- La historia no se puede editar ni borrar. Lo impide la base.

## Lo que se levanta con cada cliente

1. Etapas, días máximos, tarea de cada una y motivos de pérdida: [`embudo.py`](servicio/src/crm/embudo.py).
2. Si cada vendedor debe ver solo lo suyo. **Aquí todo el equipo ve todo**; cambiarlo afecta a
   las políticas de la base, no solo a la pantalla.
3. Desde qué cuenta salen los correos, y con qué proveedor.

## Cómo está hecho

```
Navegador ──> Web (Next.js) ──> API (FastAPI) ──> PostgreSQL <── Trabajador ──> Correo
Servidor de la landing ──────> POST /captacion ──┘   (cola)              └────> n8n, Make…
```

| Parte | Dónde |
|---|---|
| Páginas y textos | `app/`, `lib/`, `componentes/` |
| Nombre, soporte y colores | `contenido/sitio.json` |
| Qué pasa cuando pasa algo | `servicio/src/crm/reacciones.py` |
| Cola y reintentos | `servicio/src/crm/cola.py` y `trabajador.py` |
| Sesión y componentes | [`paquetes/panel`](../../paquetes/panel/) |
| Roles, auditoría y aislamiento | [`nucleo-servicios`](../nucleo-servicios/README.md) |

**La cola está en PostgreSQL y no en Celery con Redis**, que es lo que recomienda la
arquitectura. Así el aviso y la venta se guardan juntos o no se guarda ninguno, y no hay otro
servicio que mantener. Si un cliente manda miles de mensajes por hora, se cambia `cola.py`.

Un envío que falla por la red espera 1 minuto, 5, 30, 2 horas y 12 horas. Después queda a la
vista como fallido. Si el proceso muere justo al mandar, ese correo puede llegar dos veces.

## Conectar un formulario

En **Entradas** se crea un token por formulario. El **servidor** de la web, nunca el
navegador del visitante, llama a la API:

```http
POST /captacion
Authorization: Bearer crm_…
Content-Type: application/json

{"nombre": "Ana", "correo": "ana@ejemplo.pe", "telefono": null, "empresa": null, "mensaje": "…"}
```

Hace falta correo o teléfono. La respuesta es siempre `202`, sin decir si ya era un contacto.
La landing de la plantilla 01 todavía no lo llama: se conecta con cada cliente.

## Avisar a otro sistema

Con `CRM_WEBHOOK_URL` cada cambio de una venta se manda por `POST`. Quien recibe debe comprobar
`X-Firma`, que es HMAC-SHA256 de `X-Momento` + `.` + cuerpo, rechazar los `X-Momento`
antiguos y usar `X-Envio` para no procesar dos veces.

## Lo que no hace

- **No manda WhatsApp**: abre la conversación en el equipo de quien vende. La API oficial pide
  cuenta verificada y plantillas aprobadas; sería un canal más en `canales.py`.
- No lee la bandeja de entrada: la respuesta le llega a quien escribió, y se anota a mano.
- No hace envíos masivos, no importa contactos desde Excel y no emite cotizaciones ni comprobantes.
- No une contactos repetidos ni borra uno a pedido suyo: eso último hay que resolverlo antes de
  usarlo con datos reales, por la Ley 29733.

## Arranque local con datos ficticios

Requisitos: Node 24, pnpm, Python 3.13, uv y PostgreSQL 16 o superior.

```bash
# 1. API. Los roles y las claves se explican en el README del núcleo.
cd plantillas/crm/servicio
uv sync
cp .env.example .env                 # y ponga valores propios
uv run --env-file .env alembic upgrade head   # con el rol app_owner
uv run --env-file .env python -m crm.demo
uv run --env-file .env uvicorn crm.app:app --port 8102

# 2. Trabajador, en otra terminal. Con CRM_CARPETA_CORREOS deja archivos .eml y no manda nada.
cd plantillas/crm/servicio
uv run --env-file .env python -m crm.trabajador

# 3. Web, en otra terminal
cd plantillas/crm
cp .env.example .env.local
pnpm dev -p 3122 -H 127.0.0.1        # abra http://127.0.0.1:3122
```

## Pruebas

```bash
cd plantillas/crm/servicio
export PGHOST=localhost PGUSER=postgres PGPASSWORD=... CLAVE_OWNER=clave_owner_pruebas CLAVE_APP=clave_app_pruebas
PROYECTO="$PWD" ../../nucleo-servicios/scripts/preparar_bd_pruebas.sh
uv run pytest
```

## Antes de publicarla

- La web va detrás de un proxy inverso con HTTPS. De la API solo se expone `/captacion`, con
  límite de intentos por IP.
- El trabajador es un proceso aparte y hay que vigilarlo: si se detiene, los correos esperan en
  la cola y no salen.
- El dominio del remitente necesita SPF, DKIM y DMARC, o los correos irán a spam. **No se ha
  probado con un servidor de correo real.**
- El formulario que capta debe pedir el consentimiento y enlazar el aviso de privacidad. Los
  dos los aporta cada cliente.
- El proxy inverso debe escribir `X-Forwarded-For`; de ahí sale la IP de la auditoría.
  Uvicorn necesita `--forwarded-allow-ips` con la dirección de la web.
- La web corre en **un solo proceso**: ver `paquetes/panel/src/renovacion.ts`.
