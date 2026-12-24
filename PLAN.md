# Plan · NinjaTech Forja

Actualizado el 24 de diciembre de 2026.

**Estado:** referencias visuales aceptadas y medidas. La landing ya usa el sistema de diseño propuesto y espera la aprobación de Mark.

## Ahora

| ID | Tarea | Responsable | Estado | Hecho cuando |
|---|---|---|---|---|
| T-03 | [Sistema de diseño](docs/DESIGN.md) ([#9](https://github.com/marksato13/ninjatech-forja/pull/9)) | Claude | EN CURSO | Mark lo aprueba (T-04) |
| T-05 | Variables del sistema en `paquetes/tokens` ([#10](https://github.com/marksato13/ninjatech-forja/pull/10)) | Claude | EN CURSO | Se aprueba T-04 y el CI pasa |
| T-06 | Interfaz de `landing-corporativo` | Claude | EN CURSO | Se aprueba T-04 y pasan los casos de [ACEPTACION.md](docs/ACEPTACION.md) |
| T-32 | Kit de despliegue ([#4](https://github.com/marksato13/ninjatech-forja/pull/4)) | Claude | EN CURSO | Un portal independiente arranca con datos ficticios |
| T-14 | Núcleo de servicios ([#1](https://github.com/marksato13/ninjatech-forja/pull/1) y [#6](https://github.com/marksato13/ninjatech-forja/pull/6)) | Claude | EN CURSO | Un proyecto lo adopta y pasan sus pruebas |
| T-25 | Facturación por OSE ([#3](https://github.com/marksato13/ninjatech-forja/pull/3)) | Claude | EN CURSO | Se prueban emisión, rechazo y reintento con el OSE elegido |

## Decisiones pendientes

- Mark: aprobar el sistema de diseño (T-04).
- Mark: elegir el OSE (T-25).
- Mark: decidir si la landing vive aquí o en [`ninjatech-base-web-corporativa`](https://github.com/marksato13/ninjatech-base-web-corporativa). Hoy está en los dos.

## Hecho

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
