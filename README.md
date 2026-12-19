# NinjaTech Forja

Donde se fabrican los sistemas. Si el Dojo es donde se entrena, la Forja es
donde se hace lo que se entrega.

Sistemas base reutilizables para proyectos de cliente. Cada plantilla se entrega
lista para producción y se adapta a un cliente nuevo **sin tocar el código**.

> **La arquitectura no se decide aquí.** Antes de construir una plantilla nueva
> se lee [`ninjatech-arquitectura`](https://github.com/marksato13/ninjatech-arquitectura):
> qué tipo de sistema es, qué arquitectura le toca y, sobre todo, cuál **no**.

## La regla que rige todo este repositorio

Una plantilla nueva para un cliente nuevo se hace cambiando **dos cosas**:

| Archivo | Qué controla |
|---|---|
| `contenido/sitio.json` | Todo lo que el sitio **dice**: textos, secciones, servicios, contacto |
| `paquetes/tokens` | Todo lo que el sitio **parece**: color, tipografía, espaciado, radios |

Si para un cliente nuevo hay que editar un `.tsx`, es que la plantilla tiene un
hueco. Ese hueco se arregla en la plantilla, no en la copia del cliente.

## Estructura

```
ninjatech-plantillas/
├── plantillas/
│   ├── landing-corporativo/     Plantilla 01: landing + sitio corporativo
│   └── nucleo-servicios/        Plantilla 02: núcleo FastAPI (auth, multi-empresa, auditoría)
├── paquetes/
│   ├── tokens/                  Tokens de diseño (el punto de intercambio visual)
│   └── ui/                      Componentes compartidos entre plantillas
├── docs/
│   ├── CATALOGO.md              Qué plantilla sirve para qué venta
│   └── ingenieria-inversa/      Sistemas de diseño medidos de sitios de referencia
└── .github/workflows/           CI: tipos, lint, build y accesibilidad
```

## Stack

Plantillas de interfaz:

- **Next.js 15** (App Router) + **TypeScript** en modo estricto
- **pnpm workspaces** para el monorepo
- Contenido en JSON validado con **Zod**, de modo que un contenido mal escrito
  falla en el *build*, no delante del cliente
- Sin dependencias de UI pesadas: los componentes son propios y viven en
  `paquetes/ui`

Núcleo de servicios (T-11): **FastAPI** + PostgreSQL, gestionado con **uv**,
fuera del workspace de pnpm. Detalle en su README.

## Requisitos

- Node 24+ · pnpm 11+

## Arranque

```bash
pnpm install
pnpm --filter landing-corporativo dev
```

## Estado

| Plantilla | Estado |
|---|---|
| `landing-corporativo` | Andamiaje. Pendiente el sistema de diseño. |
| `nucleo-servicios` | Rebanada 1 de 6 hecha: identidad, MFA, RLS y auditoría. Ver su [README](plantillas/nucleo-servicios/README.md). |

El sistema de diseño se extrae de sitios de referencia con el método descrito en
[`docs/ingenieria-inversa/METODO.md`](docs/ingenieria-inversa/METODO.md).
Hasta que exista esa dirección, no se escribe interfaz: una interfaz sin
dirección sale genérica y no se puede vender dos veces.
