# Plantilla 02 · Núcleo de servicios

El cimiento de los tipos C (portal de cliente), E (CRM) y F (ERP): quién entra,
a qué empresa pertenece, qué puede hacer y qué queda registrado. Implementa
T-14 sobre las especificaciones T-12 (multi-empresa) y T-13 (roles según
OWASP ASVS 5.0) y las decisiones de Mark del 19 dic 2026.

Stack fijado en T-11: **FastAPI** + SQLAlchemy 2 + Alembic sobre **PostgreSQL**.

## Qué decide este núcleo

| Tema | Cómo queda | Origen |
|---|---|---|
| Aislamiento | Una base compartida. `organization_id` en toda tabla de empresa, RLS **activado y forzado**, contexto fijado por transacción con `set_config(..., true)` | T-12, decisión de Mark |
| Rol de la app | `app_request`: sin `SUPERUSER`, sin `BYPASSRLS`, no es dueño de tablas, sin `DELETE` | T-12 |
| Empresa activa | Cabecera `X-Organizacion` en cada petición. Es solo un selector: la guardia comprueba en la base la membresía activa. Ajena o inexistente: **404** | T-12, 03-CAPAS-BASE |
| Nivel de seguridad | ASVS 5.0 L2 + cinco requisitos de L3 | T-13, decisión de Mark |
| MFA | Obligatoria para todos, también usuarios cliente. TOTP con secreto cifrado y código de un solo uso | Decisión de Mark |
| Roles de empresa | `admin` y `usuario`. Una persona de fuera entra con el rol `cliente`, atada a un solo cliente | Decisión de Mark; `cliente` se añadió para la plantilla 04 |
| Alcance | `app.current_alcance` dice si mira el equipo o un cliente. Sin alcance la base no entrega datos de clientes. Es una segunda barrera RLS, además de la empresa | Plantilla 04 |
| Confirmación | La transacción se confirma antes de responder (`scope="function"`): un fallo al guardar nunca se ve como éxito | Plantilla 04 |
| Roles de Ninja Tech | `plataforma_admin` (no lee datos de negocio) y soporte temporal (rebanada 3) | T-13 |
| Revocación | Los permisos no viajan en el token: se leen en cada petición. Quitar un rol o desactivar a alguien rige en la petición siguiente | ASVS V8.3.2 (L3) |
| Auditoría | Toda mutación, en la misma transacción. La app solo puede insertar; ni el dueño puede editarla | 04-INGENIERIA-TRANSVERSAL |
| Bitácora de seguridad | Entradas, MFA, negaciones y todo lo que hace el admin de plataforma, en su propia transacción | T-13, sección 9 |
| Fechas | `timestamptz`, guardadas en UTC | 03-CAPAS-BASE |

## Rebanadas

Se construye en rebanadas verticales (04-INGENIERIA-TRANSVERSAL, §5). Cada una
termina con migración, rutas, auditoría y pruebas.

| # | Rebanada | Estado |
|---|---|---|
| 1 | **Identidad y aislamiento:** organizaciones, usuarios por invitación, entrada con MFA, sesiones revocables, membresías y roles, RLS, auditoría, bitácora, y «crear cliente» como ejemplo de punta a punta | **Hecha** |
| 2 | **Sesión completa:** refresco con rotación (reusar un token revoca la sesión), inactividad y vencimiento absoluto, freno de intentos por cuenta, reautenticación para operaciones sensibles (V7.5.3), ver y cerrar sesiones propias, cambio de clave y de MFA | **Hecha** |
| 3 | Acceso de soporte: solicitud, aprobación del admin del cliente, máximo 8 h renovable, registro de toda decisión, corte por el cliente | Pendiente |
| 4 | Colas: Celery sobre Redis (**por confirmar**, T-10), cada trabajo con su empresa y el consumidor la vuelve a fijar, claves `org:{id}:` | Pendiente |
| 5 | Observabilidad y bitácora externa: logs JSON con id de petición, envío de la bitácora a un sistema separado (Wazuh, T-63), freno de intentos por IP | Pendiente |
| 6 | Adaptadores: correo de invitación, almacenamiento de archivos con prefijo `orgs/{id}/` | Pendiente |

## Tiempos de sesión

ASVS pide que estén documentados y justificados (V7.1.1, V7.3.1, V7.3.2). Todos se
cambian por variable de entorno.

| Qué | Por defecto | Variable |
|---|---|---|
| Token de acceso | 15 min | `NUCLEO_JWT_MINUTOS_ACCESO` |
| Inactividad sin refrescar | 60 min | `NUCLEO_SESION_MINUTOS_INACTIVIDAD` |
| Duración absoluta de la sesión | 12 h | `NUCLEO_SESION_HORAS_MAXIMAS` |
| Ventana tras reautenticarse | 5 min | `NUCLEO_REAUTENTICACION_MINUTOS` |
| Intentos fallidos antes del freno (clave y código juntos) | 5 | `NUCLEO_INTENTOS_MAXIMOS` |
| Duración del freno | 15 min | `NUCLEO_MINUTOS_DE_BLOQUEO` |
| Sesiones simultáneas por cuenta | Sin límite; cada persona las ve y las cierra | — |

Piden reautenticación (clave y código de nuevo): invitar, cambiar rol y desactivar
miembros, crear organizaciones, cambiar la clave y cambiar la MFA.

El token de refresco es opaco y de un solo uso. Lo guarda el BFF del portal, nunca
el JavaScript del navegador (V10.1.1).

## Cómo se extiende

Una plantilla depende de este paquete por ruta y suma lo suyo, sin copiar el núcleo.
[`portal-cliente/servicio`](../portal-cliente/servicio/) es el ejemplo:

- **Permisos:** un `StrEnum` propio y `conceder(rol, permisos)`.
- **Rutas:** `crear_app()` y después `include_router`.
- **Tablas:** su migración continúa la cadena. `alembic.ini` lista las dos carpetas en `version_locations`.
- **Aislamiento:** toda tabla nueva lleva política de empresa y, si tiene `cliente_id`, política de alcance.

## Estructura

```
nucleo-servicios/
├── src/nucleo/
│   ├── auth/            guardia.py (la única puerta), roles.py, seguridad.py,
│   │                    rutas.py (entrada), sesion_rutas.py y servicio.py (sesión)
│   ├── organizaciones/  alta por plataforma, miembros, invitación
│   ├── clientes/        rebanada de ejemplo: crear y ver clientes
│   ├── auditoria/       auditoría de negocio y bitácora de seguridad
│   ├── comun/           RUC, id de petición
│   ├── catalogo_tablas.py   toda tabla, clasificada: de empresa o global
│   ├── db.py            conexión y contexto por transacción
│   └── instalar.py      alta del primer admin de plataforma
├── migraciones/         Alembic, SQL explícito para RLS y políticas
├── db/roles.sql         roles de base de datos, una vez por entorno
├── scripts/preparar_bd_pruebas.sh
└── tests/
```

## Arranque local

Requisitos: Python 3.13+, [uv](https://docs.astral.sh/uv/), PostgreSQL 16 o superior.

```bash
cd plantillas/nucleo-servicios
uv sync
cp .env.example .env            # y ponga valores propios

# 1. Roles, una vez por entorno, como administrador de la base
psql "$URL_ADMIN" -v ON_ERROR_STOP=1 -v clave_owner=... -v clave_app=... -f db/roles.sql

# 2. Migraciones, siempre como app_owner
uv run --env-file .env alembic upgrade head

# 3. Primer administrador de plataforma (no hay cuentas por defecto)
uv run python -m nucleo.instalar admin@ejemplo.pe "Nombre Apellido"

# 4. API
uv run uvicorn nucleo.app:app --reload
```

## Pruebas

Corren contra PostgreSQL real, con el rol de la aplicación y por el mismo camino
de conexión que producción.

```bash
export PGHOST=localhost PGUSER=postgres PGPASSWORD=... CLAVE_OWNER=clave_owner_pruebas CLAVE_APP=clave_app_pruebas
./scripts/preparar_bd_pruebas.sh
uv run pytest
```

Qué demuestran, entre otras:

- Con la empresa A activa, `SELECT * FROM clientes` **sin ningún WHERE** solo devuelve filas de A.
- Actualizar una fila de B desde A no afecta nada; insertar o mover una fila a B da error.
- Sin contexto, la consulta da error, no filas. Una conexión reusada no hereda la empresa anterior.
- El rol de la app no es superusuario, no tiene `BYPASSRLS` y no es dueño de tablas, leído de `pg_roles`.
- Toda tabla está clasificada, y las de empresa tienen RLS activado, forzado y con política, leído de `pg_class` y `pg_policies`.
- Por HTTP: la clave sola no da acceso; el código MFA no se reusa; salir invalida el token; un recurso de otra empresa da 404; desactivar o bajar de rol rige en la petición siguiente; toda mutación queda en auditoría.
- Toda ruta protegida declara su permiso o pasa por la guardia, y las que cambian miembros piden reautenticación.
- Sesión: el refresco rota y reusar uno revoca la sesión; vencimiento absoluto e inactividad cortan acceso y refresco; cinco fallos frenan la cuenta sin revelarlo; entrar con la clave correcta no limpia el contador de códigos; cambiar la clave cierra las otras sesiones; la MFA nueva rige solo al confirmarla.

## Abierto para Mark

- **Acceso de soporte de emergencia** (sin aprobación del cliente): no decidido. Apagado en `config.py`, no implementado.
- **Segundo aprobador** del acceso de soporte: no decidido. Uno solo por ahora.
- **`BYPASSRLS` para `app_owner`** en migraciones de datos (propuesta de T-12): no se dio. Hoy no hace falta.
- **Retención** de auditoría y bitácora: sin plazo fijado (T-12, T-13).
- **Roles Personal y Auditor** de T-13: fuera, por la decisión de dos roles. Se añaden en `auth/roles.py` si un cliente los pide.
- **Tiempos de sesión**: los de la tabla son propuesta. ASVS no fija cifras.
- **Que el admin de una empresa cierre las sesiones de otro usuario** (V7.4.5): pendiente. Una persona puede estar en varias empresas y sus sesiones no son de una sola; hoy desactivar su membresía ya le corta el acceso a esa empresa al instante.
