# NinjaTech Forja

Donde se fabrican los sistemas. Si el Dojo es donde se entrena, la Forja es
donde se hace lo que se entrega.

Forja reúne puntos de partida para proyectos de cliente. Antes de adoptar una
plantilla, revisa [qué existe, cómo probarlo y cómo volver a la versión anterior](docs/ACEPTACION.md).
Cada proyecto decide por separado si acepta el resultado y cuándo lo publica.

Antes de crear una plantilla, define el [tipo de sistema](https://github.com/marksato13/ninjatech-arquitectura/tree/main/02-ARQUITECTURAS),
el recorrido del usuario y las decisiones de arquitectura que corresponden al proyecto.

## Qué se puede adaptar

En `landing-corporativo`, empieza por el contenido y comprueba el resultado en pantalla.

| Archivo | Qué controla |
|---|---|
| `contenido/sitio.json` | Textos, orden de secciones, servicios y contacto |
| `app/globals.css` | Estilos básicos de la plantilla |

Si hace falta cambiar código, distingue lo específico del cliente de las mejoras
que otros proyectos podrían reutilizar. Los paquetes de tokens y UI están previstos.

## Estructura

```
ninjatech-forja/
├── plantillas/
│   ├── landing-corporativo/     Plantilla 01: landing + sitio corporativo
│   └── nucleo-servicios/        Plantilla 02: núcleo FastAPI (auth, multi-empresa, auditoría)
├── docs/
│   ├── ACEPTACION.md            Criterios de adopción y actualización
│   ├── CATALOGO.md              Qué plantilla sirve para qué venta
│   └── ingenieria-inversa/      Sistemas de diseño medidos de sitios de referencia
└── .github/workflows/           CI de tipos, lint y compilación
```

## Stack

- **Next.js 16** (App Router) + **TypeScript** en modo estricto
- **pnpm workspaces** para el monorepo
- Contenido en JSON validado con **Zod** al compilar
- Componentes de la portada en `app/page.tsx`

Núcleo de servicios (T-11): **FastAPI** + PostgreSQL, gestionado con **uv**,
fuera del workspace de pnpm. Detalle en su [README](plantillas/nucleo-servicios/README.md).

## Requisitos

- Node 24+ · pnpm 11.3.0 según [package.json](package.json)

## Arranque

```bash
pnpm install
pnpm --filter landing-corporativo dev
```

## Estado

| Plantilla | Estado |
|---|---|
| `landing-corporativo` | Andamiaje. Pendiente el sistema de diseño. |
| `nucleo-servicios` | Rebanadas 1 y 2 de 6: identidad, MFA, RLS, auditoría y sesión completa. Ver su [README](plantillas/nucleo-servicios/README.md). |

El sistema de diseño se extrae de sitios de referencia con el método descrito en
[`docs/ingenieria-inversa/METODO.md`](docs/ingenieria-inversa/METODO.md).
Hasta que exista esa dirección, no se escribe interfaz: una interfaz sin
dirección sale genérica y no se puede vender dos veces.
