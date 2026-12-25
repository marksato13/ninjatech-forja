# Cómo adoptar y actualizar una base de Forja

[Inicio](../README.md) · [Catálogo](CATALOGO.md) · [Plantilla corporativa](../plantillas/landing-corporativo/)

Un **consumidor** es el proyecto que incorpora una copia o instala una dependencia. Registra la decisión por proyecto y versión. Una prueba satisfactoria en un sitio deja pendiente la validación de los demás.

## Qué hay disponible

En la [revisión `d419931` de `main`](https://github.com/marksato13/ninjatech-forja/tree/d41993198de3b21072407917286acfafbf6aafc2), `landing-corporativo` incluye una [portada](../plantillas/landing-corporativo/app/page.tsx), [estilos básicos](../plantillas/landing-corporativo/app/globals.css) y [contenido de ejemplo](../plantillas/landing-corporativo/contenido/sitio.json). El [workspace](../pnpm-workspace.yaml) contempla `paquetes/*`. Después de esa revisión, [`paquetes/tokens`](../paquetes/tokens/) añade las variables del [sistema de diseño](DESIGN.md) y la landing ya las usa. [`paquetes/panel`](../paquetes/panel/) reúne lo común de los sistemas con sesión, y [`portal-cliente`](../plantillas/portal-cliente/README.md) es su primer consumidor. [`intranet`](../plantillas/intranet/README.md) es el segundo: entra con la cuenta de la empresa en vez de claves propias.

Para un tipo de sistema sin plantilla, organiza las carpetas con los [tipos A–G de arquitectura](https://github.com/marksato13/ninjatech-arquitectura/tree/main/02-ARQUITECTURAS). Son documentación sin código funcional y quedan fuera de esta revisión de Forja.

Como antecedentes, al revisar el repositorio estaban en borrador [#1 · núcleo de servicios](https://github.com/marksato13/ninjatech-forja/pull/1) y [#3 · facturación](https://github.com/marksato13/ninjatech-forja/pull/3). Seguían abiertos [#2 · referencias visuales](https://github.com/marksato13/ninjatech-forja/pull/2) y [#4 · despliegue](https://github.com/marksato13/ninjatech-forja/pull/4). Verifica siempre qué se integró en la revisión que vas a usar.

| Concepto | Qué permite afirmar | Qué comprobar |
| --- | --- | --- |
| Andamiaje | Hay una estructura que se puede adaptar. | Identifica el código ejecutable, los ejemplos y las piezas pendientes. |
| Paquete reutilizable | Existe una dependencia que otro proyecto puede instalar e importar. | Comprueba versión, origen, exportaciones y uso en un consumidor limpio. |
| Evidencia de aceptación | Un consumidor demostró un resultado en una versión y un ambiente concretos. | Conserva caso, evidencia, responsable, fecha y limitaciones. |
| Publicación | Un artefacto se distribuyó o una versión se desplegó en un destino identificado. | Registra por separado la publicación del paquete y el despliegue de cada sitio. |

## Contrato de adopción

Copia esta ficha al expediente privado de cada consumidor. En Forja usa datos ficticios y ejemplos que se puedan publicar.

| Campo | Acuerdo que debe quedar registrado |
| --- | --- |
| Alcance y responsables | Proyecto, recorrido, exclusiones, responsable de mantenimiento y persona que acepta. |
| Origen y destino | Ruta y SHA completo de la plantilla copiada, o paquete, registro y versión exacta. Identifica la revisión del consumidor y sus cambios locales. |
| Interfaz admitida | Campos, valores por defecto, rutas y comportamiento esperado. Para paquetes, añade exportaciones y dependencias que debe aportar el consumidor. |
| Compatibilidad | Entorno, versiones resueltas, archivo de bloqueo, navegadores y dispositivos probados. Marca las combinaciones pendientes. |
| Aceptación | Caso válido, caso de rechazo, evidencia por ambiente y decisión de aceptar, corregir o aplazar. |
| Actualización y vuelta atrás | Responsable, versión previa recuperable, migración necesaria, señal para revertir y prueba de recuperación. |

La [raíz](../package.json) exige Node ≥ 24 y fija pnpm 11.3.0. La [plantilla](../plantillas/landing-corporativo/package.json) declara Next.js `^16.5.3`, React `^19.3.1` y Zod `^4.6.7`. Ambos manifiestos indican `private: true` y versión `0.1.0`. Usa el [archivo de bloqueo](../pnpm-lock.yaml) para identificar las dependencias resueltas y el SHA para distinguir copias con el mismo número de versión.

## Probar cada consumidor

En una copia aislada, desde la raíz, reproduce los pasos del [flujo de integración continua](../.github/workflows/ci.yml) con Node 24. Anota el resultado real de cada paso.

```bash
pnpm install --frozen-lockfile
pnpm typecheck
pnpm lint:check
pnpm test
pnpm build
```

El flujo cubre instalación, tipos, estilo, pruebas y compilación. Completa la aceptación en el proyecto adaptado. Para la portada, inicia la versión compilada con `pnpm --filter landing-corporativo start`, que descarga `serve` y publica la carpeta `out` en local. Usa contenido ficticio y ejecuta cada prueba de rechazo en una copia temporal.

| Caso de ejemplo | Resultado esperado | Evidencia |
| --- | --- | --- |
| Cambiar marca, correo y orden de secciones en el JSON | La cabecera, el pie, la acción de contacto y el orden coinciden con lo aprobado. Revisa por separado los destinos `mailto:` escritos en las acciones. | Captura de móvil y escritorio con el destino revisado |
| Cambiar el acento en `marca.colores` por uno legible y luego por uno claro, como `#ff7800` | El legible cambia botones y enlaces sin tocar componentes. El claro detiene la compilación y dice cuánto contraste le falta. | Captura y salida de la compilación |
| Probar el sitio con teclado | El enlace de salto lleva al contenido, el foco se ve y las preguntas se abren y cierran. | Registro del recorrido y navegador |
| Introducir un correo inválido y luego, por separado, un ancla de navegación ausente | Cada compilación falla por el dato alterado. Al restaurar el contenido válido, compila de nuevo. | Salidas de ambas pruebas y de la recuperación |
| Seguir la navegación, las acciones y los enlaces de servicios | Cada enlace lleva al destino previsto, también desde la página 404. | Lista de rutas visitadas y resultado |
| Instalar un futuro paquete en un consumidor limpio | La versión fijada se instala y su interfaz pública permite compilar y ejecutar el caso acordado. | Versiones, importación mínima y resultado |

El [esquema](../plantillas/landing-corporativo/contenido/esquema.ts) valida la forma del contenido. La [comprobación de destinos](../plantillas/landing-corporativo/contenido/cargar.ts) recorre la navegación, las acciones, los servicios y los enlaces del pie. No visita las direcciones externas: ábrelas antes de aceptar. Un RUC con el dígito verificador errado detiene la construcción. `robots.txt`, `sitemap.xml` y los datos de la empresa para buscadores salen de `sitio.json`: comprueba que `seo.url` sea la dirección final. La plantilla tiene una sola página, no admite otras rutas internas y se publica en la raíz de un dominio o subdominio, no en una subcarpeta.

## Versionar, actualizar y revertir

1. **Clasifica el cambio.** Para futuros paquetes, reserva el parche para correcciones compatibles, la versión menor para ampliaciones compatibles y la mayor para rupturas del contrato. En una copia, identifica los dos SHA que se comparan. Documenta qué cambia y qué debe adaptar el consumidor.
2. **Ensaya la actualización.** En una rama del consumidor, compara el origen anterior con el nuevo y conserva las personalizaciones. Para un paquete, actualiza la versión y revisa el archivo de bloqueo. Si cambia el esquema, prueba contenido anterior y migrado. Adjunta las diferencias y repite la aceptación.
3. **Ensaya la reversión.** Si falla una ruta esencial, la compilación o el contacto, detén la adopción. Recupera juntos el artefacto anterior, su configuración y el contenido compatible. Para reconstruirlo, usa la revisión y el archivo de bloqueo anteriores. Si hubo migración, ensaya también la recuperación de datos en un entorno aislado.
4. **Cierra por consumidor.** Verifica de nuevo el recorrido tras restaurar. Registra resultado, responsable y fecha. Si el proyecto acepta la nueva versión, conserva su evidencia. Registra el despliegue únicamente cuando se ejecute, con destino y verificación posterior.
