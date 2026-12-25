# Sistema de diseño de la Forja

Estado: **aprobado por Mark el 24 de diciembre de 2026 (T-04)**. Sale del
[estudio de referencias](ingenieria-inversa/servicios-ti-pymes.md) y está en
código en `paquetes/tokens` (T-05).

## Idea

La plantilla se comporta como un buen informe técnico: dice qué hay, quién responde y
qué sigue. Un solo elemento llama la atención, el **plano**: un diagrama plano con lo que
se va a revisar, dibujado con el contenido de cada cliente. Lo demás se mantiene callado.

- El contenido va alineado a la izquierda. Desde 1024 px, cada sección lleva su título en
  una columna y el contenido en la otra, para recorrer la página solo por los títulos.
- Los servicios son una lista con líneas, no tarjetas iguales: se comparan mejor.
- El color de acento marca la acción principal y los enlaces. No decora.
- Hay un solo bloque oscuro por página: el cierre con el contacto.

## Marca del cliente

El cliente cambia su marca en `contenido/sitio.json`, sin tocar los componentes:

| Dato | Obligatorio | Regla |
|---|---|---|
| Nombre y descriptor | Sí | Se ven en la cabecera |
| Color de acento | No. Por defecto, el de NinjaTech | Contraste de 4,5:1 o más sobre el fondo y la superficie |
| Color de tinta | No. Por defecto, el de NinjaTech | Contraste de 10:1 o más sobre el fondo, porque de ella sale el texto suave |

El texto sobre el acento es siempre blanco: un acento que cumple sobre el fondo también
cumple con el blanco. Una marca clara, como un naranja o un amarillo, usa aquí una versión
más oscura de su color. Si un color no cumple, la compilación falla y dice cuánto le
falta. Kuro no forma parte de la plantilla.

## Color

| Variable | Valor | Uso | Contraste sobre el fondo |
|---|---|---|---|
| `--color-fondo` | `#F6F7F9` | Página | |
| `--color-superficie` | `#FFFFFF` | Plano y zonas destacadas | |
| `--color-tinta` | `#0F1C2E` | Texto, titulares y bloque de cierre | 16,0:1 |
| `--color-tinta-suave` | `#495971` | Texto secundario | 6,6:1 |
| `--color-linea` | `#D5DBE4` | Separadores. Nunca el único límite de un control | 1,3:1 |
| `--color-borde` | `#64748B` | Borde de controles | 4,4:1 (mínimo 3:1) |
| `--color-acento` | `#2563EB` | Acción principal y enlaces | 4,8:1 |

Los neutros tiran a azul para acompañar a la tinta de la marca. El tema oscuro no
entra en esta versión.

### Estados

Propuestos con la plantilla 04, pendientes de aprobación. Todos superan 4,5:1 sobre el
fondo y la superficie, y una prueba lo comprueba.

| Variable | Valor | Uso | Forma de la marca |
|---|---|---|---|
| `--color-correcto` | `#0B6B45` | Resuelto, pagado, con acceso | Cuadrado lleno |
| `--color-aviso` | `#8A5300` | Alguien tiene que actuar | Rombo vacío |
| `--color-riesgo` | `#B42318` | Vencido, error, acción que quita algo | Rombo lleno |

El estado siempre se escribe. El color y la forma solo ayudan a encontrarlo.

## Tipografía

**Atkinson Hyperlegible Next**, en pesos 400 y 600. Se diseñó para leerse bien con baja
visión y distingue `I`, `l`, `1`, `0` y `O`, algo útil en un sector lleno de nombres de
equipo, direcciones IP y versiones. Tiene una hermana monoespaciada, Atkinson
Hyperlegible Mono, que solo se carga donde haya datos técnicos. No es la fuente de
ninguna de las tres referencias.

La escala es una lista corta y no una razón constante: ninguna referencia usa razón
constante, y siete tamaños bastan.

| Tamaño | Interlineado | Uso |
|---|---|---|
| 14 px | 1,5 | Notas y pie |
| 16 px | 1,5 | Texto en móvil y controles |
| 18 px | 1,55 | Texto desde 768 px y preguntas |
| 24 px | 1,3 | Título de servicio |
| 32 px | 1,2 | Título de sección y titular en móvil |
| 48 px | 1,1 | Titular desde 768 px |
| 64 px | 1,05 | Titular de hasta 40 caracteres, desde 1024 px |

El texto corrido no pasa de 66 caracteres por línea. Los tamaños se escriben en `rem`
para respetar el tamaño de letra del navegador.

## Espacio y forma

- Escala: 4, 8, 12, 16, 24, 32, 48, 64 y 96 px.
- Aire entre secciones: 64 px en móvil y 96 px desde 1024 px.
- Contenido de hasta 1200 px, con margen lateral de 16 px y de 24 px desde 390 px.
- Radio de 6 px en controles y de 12 px en superficies. Sin sombras: separa la línea.
- Área mínima de toque de 44 px.

## Densidad

| Nivel | Dónde | Estado |
|---|---|---|
| Amplia | Páginas públicas | Definida aquí |
| Media | Portal, intranet y marketplace | Propuesta en `paquetes/panel`, pendiente de aprobación |
| Alta | CRM y ERP | Propuesta en `paquetes/panel`, sin referencia medida y pendiente de aprobación |

En la densidad media, el título de página es de 32 px y el de sección de 24 px. El texto
queda en 16 px y las filas de tabla llevan 12 px de aire. El menú va a la izquierda desde
1024 px y tras un botón por debajo. Una tabla con menos de 672 px pasa a fichas. No hay
animaciones de entrada: es una herramienta de uso diario. El tronco con ramas del plano
se reutiliza para lo pendiente y para las conversaciones.

La densidad alta se pide con `data-densidad="alta"` y solo actúa con ratón y desde 1024 px:
texto de 14 px, controles de 32 px y filas con 8 px de aire. Con el dedo, a cualquier ancho,
todo conserva los 44 px y el texto de 16 px.

## Movimiento

| Qué se mueve | Duración | Motivo |
|---|---|---|
| Color y borde de enlaces y botones | 120 ms | Confirma que el control responde |
| Pulsar un botón | 120 ms | Confirma la pulsación |
| Abrir una pregunta | 180 ms | Muestra de dónde sale la respuesta |
| Líneas del plano, una vez al cargar | 600 ms | Lleva la vista del centro a lo que se revisa |

La curva es `cubic-bezier(0.2, 0, 0, 1)`: responde rápido y frena suave. No hay
apariciones al desplazarse, carruseles ni bucles. Con `prefers-reduced-motion` el plano
aparece ya dibujado y las preguntas se abren sin transición.

## Fuera de este sistema

Degradados, sombras, tarjetas repetidas, etiquetas en mayúsculas sobre los títulos,
numeración decorativa, fotos de archivo y cifras sin fuente.
