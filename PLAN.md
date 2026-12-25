# Plan · NinjaTech Forja

Actualizado el 25 de diciembre de 2026.

**Estado:** la landing está lista para usarse. Mark pidió el 25 de diciembre de 2026 completar las plantillas que faltan: portal de cliente, intranet, CRM, ERP, marketplace y portal de contenidos, una por una y con un PR cada una. T-32 y T-25 siguen en pausa.

## Ahora

| ID | Tarea | Responsable | Estado | Hecho cuando |
|---|---|---|---|---|
| T-32 | Kit de despliegue ([#4](https://github.com/marksato13/ninjatech-forja/pull/4)) | Claude | BLOQUEADA: falta un proyecto que la pida | Un portal independiente arranca con datos ficticios |
| Plantilla 08 | [Intranet](plantillas/intranet/README.md): cuenta de la empresa, trámites, documentos, comunicados y personas | Claude | HECHA: [#17](https://github.com/marksato13/ninjatech-forja/pull/17) | CI en verde y fusión autorizada |
| Plantilla 09 | [CRM](plantillas/crm/README.md): embudo, contactos, tareas, correos en cola y entradas de interesados | Claude | EN CURSO: PR abierto | CI en verde y fusión autorizada |
| Plantillas 10 a 12 | ERP, marketplace y portal de contenidos | Claude | PENDIENTE: después de la 09 | Cada una con su PR |
| T-14 | [Núcleo de servicios](plantillas/nucleo-servicios/README.md): rebanadas 3 a 6 | Claude | BLOQUEADA: falta un proyecto que las pida | Un proyecto lo adopta y pasan sus pruebas |
| T-25 | Facturación por OSE ([#3](https://github.com/marksato13/ninjatech-forja/pull/3)) | Claude | BLOQUEADA: falta un proyecto que la pida | Se prueban emisión, rechazo y reintento con el OSE elegido |

## Decisiones pendientes

- Mark: elegir el OSE (T-25).

## Hecho

- Plantilla 04 · [Portal de cliente](plantillas/portal-cliente/README.md) con `paquetes/panel` ([#16](https://github.com/marksato13/ninjatech-forja/pull/16)). Falta probarla con un cliente real.
- T-14, rebanadas 1 y 2 · Núcleo de servicios: empresas, roles, auditoría, MFA y sesiones ([#1](https://github.com/marksato13/ninjatech-forja/pull/1) y [#6](https://github.com/marksato13/ninjatech-forja/pull/6)).
- Plantilla `portafolio-profesional`: un contenido, seis diseños y formulario de edición. Falta probarla con una persona real.
- La landing vive solo aquí. Mark archivó los siete repositorios `ninjatech-base-*` el 24 de diciembre de 2026.
- Landing para buscadores: `robots.txt`, `sitemap.xml`, datos de la empresa y validación del RUC, rescatados de `ninjatech-base-web-corporativa` ([#13](https://github.com/marksato13/ninjatech-forja/pull/13)).
- T-06 · Interfaz de `landing-corporativo` ([#11](https://github.com/marksato13/ninjatech-forja/pull/11)). Falta el icono del sitio, que necesita el logotipo.
- T-05 · Variables del sistema en `paquetes/tokens` ([#10](https://github.com/marksato13/ninjatech-forja/pull/10)).
- T-03 y T-04 · [Sistema de diseño](docs/DESIGN.md), aprobado por Mark el 24 de diciembre de 2026 ([#9](https://github.com/marksato13/ninjatech-forja/pull/9)).
- T-02 · [Medidas de Tailscale, Vercel y Culqi](docs/ingenieria-inversa/servicios-ti-pymes.md#medido).
- T-01 · Referencias visuales y dirección de partida ([#2](https://github.com/marksato13/ninjatech-forja/pull/2)).
- Andamiaje de la landing con contenido validado y CI. Criterios de adopción en [ACEPTACION.md](docs/ACEPTACION.md).

## Dónde está el detalle

- Identificadores y dependencias: [tablero de arquitectura](https://github.com/marksato13/ninjatech-arquitectura/blob/main/05-TABLERO/TAREAS.md).
- Qué plantilla sirve para qué: [CATALOGO.md](docs/CATALOGO.md).

## Cómo se mantiene

- Estados: `PENDIENTE`, `EN CURSO`, `BLOQUEADA` y `HECHA`. Una tarea bloqueada dice qué la bloquea.
- Un identificador no se reutiliza ni se renumera.
- Nada pasa a `HECHA` sin un enlace a su prueba o a su PR.
- El PR que cambia el estado de una tarea actualiza esta página.
