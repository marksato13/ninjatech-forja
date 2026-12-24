# Estudio: servicios de TI para pymes

Sector: ciberseguridad, infraestructura y desarrollo de software para pymes
peruanas sin área de sistemas propia. Alimenta `paquetes/tokens` y, a través de
ellos, los siete sistemas base (A-G).

Estado: **medido · sistema propuesto, pendiente de aprobar (T-04)**.

## Referencias

Elegidas el 19 de diciembre de 2026. Las frases las propuso Claude y GOKU las
aceptó tal cual; no son palabras suyas, y se pueden corregir antes de medir.

| Referencia | Dirección revisada | Qué se le envidia, en una frase |
|---|---|---|
| Tailscale | https://tailscale.com/index | Explica seguridad de red con cercanía y diagramas planos, sin el dramatismo habitual del sector. |
| Vercel | https://vercel.com/platform | Una base técnica casi monocroma sobre una cuadrícula estricta, sobria para servir a siete tipos de sistema distintos. |
| Culqi | https://culqi.com/ | Habla a la pyme peruana en español directo y ordena su oferta en tarjetas de producto fáciles de recorrer. |

Cada una aporta una virtud distinta, como pide el [método](METODO.md): Tailscale el
tono y la forma de explicar, Vercel el sistema (cuadrícula, escala, contención) y
Culqi la cercanía local y la organización de la oferta.

### Candidatas descartadas

Cloudflare, Linear, Stripe y Fly.io se propusieron en la misma ronda y no se
eligieron.

## Dirección

Esto es la dirección de partida, no el sistema. Los valores concretos salen de
medir las tres referencias (paso 2 del método) y se escriben más abajo, cada uno
con su porqué.

- **Paleta:** base neutra casi monocroma (de Vercel), con un solo color de acento
  para acciones y estados. El acento sale de la marca de cada proyecto, no de las
  referencias. El de NinjaTech es solo el valor por defecto: se cambia sin tocar
  los componentes y se comprueba el contraste del nuevo. Los colores de estado
  (riesgo, correcto, aviso) se reservan para datos, no para decorar.
- **Tipografía:** una sola familia sans de lectura cómoda, más una monoespaciada
  para datos técnicos (IP, versiones, código). Escala corta, de pocos
  tamaños. Titulares cortos y afirmativos.
- **Densidad:** aire generoso en las páginas públicas (sitio corporativo, CMS) y
  densidad media en portal, intranet y marketplace, y densidad alta en CRM y ERP,
  donde se trabaja todo el día con tablas y listas. Las tres comparten la misma
  cuadrícula y la misma escala de espaciado.
- **Tono visual:** técnico pero cercano. Diagramas planos (de Tailscale) e
  ilustración puntual, nunca como decoración de fondo. Kuro ilustra solo los
  sitios de NinjaTech; un cliente usa la suya o ninguna. Nada de candados
  brillantes, hackers encapuchados ni fondos de código verde.
- **Tono del texto:** español peruano directo y de usted en lo comercial, como ya hace
  `sitio.json`. De Culqi se toman las frases cortas que dicen qué se hace y qué se
  entrega, no el tuteo.

## Medido

El 24 de diciembre de 2026, con Playwright y Chromium, sobre los estilos calculados de
las tres páginas a 390, 768 y 1440 px. Se excluyeron los avisos de cookies, las
ventanas promocionales y los botones flotantes. Son medidas de una sola página por
sitio, no de su sistema completo.

### Tipografía

Tamaño en px / interlineado / peso.

| Medida | Tailscale | Vercel | Culqi |
|---|---|---|---|
| Familias | Inter y una monoespaciada | Geist Sans y Geist Mono | DM Sans |
| Titular mayor, 1440 px | 64 / 1,1 / 500 | 64 / 1,0 / 450 | 48 / 1,33 / 700 |
| Titular mayor, 768 px | 56 / 1,1 / 500 | 64 / 1,0 / 450 | 48 / 1,33 / 700 |
| Titular mayor, 390 px | 40 / 1,1 / 500 | 40 / 1,2 / 450 | 32 / 1,25 / 700 |
| Texto corrido, 1440 px | 16 / 1,5 / 400 | 18 / 1,56 / 400 | 16 / 1,25 / 300 |
| Texto corrido, 390 px | 14 / 1,5 / 400 | 16 / 1,5 / 400 | 16 / 1,25 / 300 |
| Espacio entre letras del titular | -0,01 em | -0,06 em | 0 |
| Tamaños principales, 1440 px | 12, 14, 16, 20, 32, 48, 64 | 12, 14, 16, 18, 32, 48, 56, 64 | 12, 14, 16, 18, 24, 40, 48 |

Ninguna crece con una razón constante. Las tres van de 2 en 2 px en los textos
pequeños y dan saltos grandes en los titulares.

### Medida de línea

Caracteres por línea en los párrafos de más de 90 caracteres.

| Ancho | Tailscale | Vercel | Culqi |
|---|---|---|---|
| 1440 px | 35 a 43 en tarjetas, hasta 71 en la entrada | 56 a 67 | 54 a 67 (3 párrafos) |
| 390 px | 30 a 48 | 37 a 43 | Hasta 44 (3 párrafos) |

### Espacio y ancho

| Medida | Tailscale | Vercel | Culqi |
|---|---|---|---|
| Valores más repetidos | 4, 8, 12, 20, 24, 32, 64 | 2, 4, 6, 12, 24, 32, 120 | 4, 8, 16, 24, 32 |
| Aire sobre los titulares, 1440 px | 65 px | 120 px | 24 a 64 px |
| Aire sobre los titulares, 390 px | 65 px | 72 px | 16 a 64 px |
| Ancho máximo declarado | 1440 px | 1448 px | 1480 px |
| Margen lateral, 390 px | 24 px | 24 px | 16 px |
| Rejilla, 1440 px | 12 columnas, separación de 8 a 24 px | 12 columnas, separación de 24 px | Sin rejilla CSS amplia; separación de 8 a 24 px |

El aire sobre los titulares es el mayor relleno o margen superior entre el titular y la
raíz de la página.

### Color y contraste

| Rol | Tailscale | Vercel | Culqi |
|---|---|---|---|
| Fondo dominante | `#f9f7f6` | `#fafafa` | `#ffffff` y grises `#f4f4f5`, `#f9f9fa` |
| Texto principal | `#2e2d2d` al 80 % | `#4d4d4d`, titulares `#171717` | `#3d3d3e` y `#121314` |
| Contraste del texto | 6,9:1 | 8,1:1, titulares 17,2:1 | 10,9:1 |
| Acción principal | `#1f1e1e` con texto blanco | `#171717` con texto blanco | `#ff7800` con texto blanco: **2,7:1** |
| Acento | `#d04841`, en una tarjeta | Ninguno en esta página | `#ff7800`, en botones y enlaces |

WCAG AA pide 4,5:1 para texto normal. El botón de Culqi no llega, y tampoco su texto
gris `#818282` sobre blanco (3,9:1).

### Bordes, radios y botones

| Medida | Tailscale | Vercel | Culqi |
|---|---|---|---|
| Radio de tarjetas | 16 px | 2 px | 24 px |
| Radio de botones | 8 px y píldora | 6 px y píldora | 8 px y píldora |
| Alto del botón principal | 36 px | 40 px | 40 px |
| Separación de superficies | Borde de 1 px, `#eeebea` | Borde de 1 px, `#e6e6e6` | Sombra doble y suave |

### Movimiento

| Medida | Tailscale | Vercel | Culqi |
|---|---|---|---|
| Color en enlaces y botones | 0,2 s | 0,1 a 0,15 s | 0,15 s |
| Aparición por opacidad | 0,3 s | 0,3 s | 0,3 a 0,5 s |
| Curva dominante | `cubic-bezier(0.4, 0, 0.2, 1)` | La misma | `ease` y `ease-in-out` |
| Movimiento continuo | Una banda que tarda 150 s por vuelta | Ninguno observado | Un carrusel con transición de 6 s |
| Con `prefers-reduced-motion` | La banda sigue | Sin movimiento que parar | El carrusel sigue |

## Descartado y por qué

- **Botón naranja con texto blanco (Culqi):** no cumple el contraste mínimo.
- **Botones de 36 y 40 px:** la plantilla ya fija 44 px como área mínima de toque.
- **Párrafo de 14 px en móvil (Tailscale):** encoge el texto donde más cuesta leerlo.
- **Interlineado de 1,25 y peso 300 (Culqi, medido en sus listas):** líneas apretadas y trazo
  fino, poco cómodos para texto corrido.
- **Carrusel y banda continua:** se mueven sin que nadie lo pida y siguen con el
  movimiento reducido activado.
- **Espacio entre letras de -0,06 em (Vercel):** responde a su tipografía. Se decide con
  la nuestra.
- **Radio de 2 px, radio de 24 px, naranja, rojo y fuentes propias:** son decoración o
  identidad de cada marca, no sistema.

## Para el sistema (T-03)

Lo medido apoya la dirección en casi todo. Quedan estos puntos por decidir:

1. **La escala con razón constante no sale de las referencias.** Ninguna la usa. T-03
   debe justificarla por sí misma o pasar a una lista corta de tamaños.
2. **Coinciden las tres:** base neutra clara, una familia sans, espaciado que se apoya
   en 4 px, 32 a 40 px de titular mayor en móvil y transiciones de 0,1 a 0,3 s.
3. **Párrafo:** 16 px o más en todos los anchos, con interlineado de 1,5 y hasta unos 67
   caracteres por línea, como Vercel.
4. **Densidad alta (CRM y ERP):** ninguna de estas páginas sirve para medirla, porque
   las tres son comerciales. Hace falta otra fuente antes de fijarla.

## Sistema resultante

Está en [DESIGN.md](../DESIGN.md). Decide los puntos anteriores: lista corta de tamaños,
texto de 16 a 18 px y densidad alta aplazada hasta medir una referencia de ese tipo.
