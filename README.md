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
| `app/globals.css` | Estilos de la plantilla |
| `paquetes/tokens` | Colores, tipografía y espacios. La marca del cliente se define en `sitio.json` |

Si hace falta cambiar código, distingue lo específico del cliente de las mejoras
que otros proyectos podrían reutilizar. Los sistemas con sesión comparten `paquetes/panel`.

## Estructura

```
ninjatech-forja/
├── plantillas/
│   ├── landing-corporativo/     Plantilla 01: landing + sitio corporativo
│   ├── nucleo-servicios/        Plantilla 02: núcleo FastAPI (auth, multi-empresa, auditoría)
│   ├── portal-cliente/          Plantilla 04: portal donde cada cliente ve lo suyo
│   ├── intranet/                Plantilla 08: intranet con la cuenta de la empresa
│   ├── crm/                     Plantilla 09: embudo, contactos y envíos en cola
│   └── portafolio-profesional/  Plantilla 07: portafolio de una persona, seis diseños
├── paquetes/
│   ├── panel/                   Sesión, entrada con MFA, estructura, tablas y formularios
│   └── tokens/                  Variables del sistema de diseño y marca del cliente
├── docs/
│   ├── ACEPTACION.md            Criterios de adopción y actualización
│   ├── DESIGN.md                Sistema de diseño aprobado
│   ├── CATALOGO.md              Qué plantilla sirve para qué venta
│   └── ingenieria-inversa/      Sistemas de diseño medidos de sitios de referencia
└── .github/workflows/           CI de tipos, lint y compilación
```

## Stack

- **Next.js 16** (App Router) + **TypeScript** en modo estricto
- **pnpm workspaces** para el monorepo
- Contenido en JSON validado con **Zod** al compilar
- Componentes de la portada en `componentes/`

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

Qué está en curso y qué sigue: [PLAN.md](PLAN.md).

| Plantilla | Estado |
|---|---|
| `landing-corporativo` | Lista para adaptar a un cliente. Falta el icono del sitio. |
| `portafolio-profesional` | [Seis diseños](plantillas/portafolio-profesional/README.md), con ejemplos de psicología, ingeniería civil y arquitectura. Falta probar la edición con un cliente. |
| `nucleo-servicios` | Rebanadas 1 y 2 de 6: identidad, MFA, RLS, auditoría y sesión completa. Ver su [README](plantillas/nucleo-servicios/README.md). |
| `portal-cliente` | Completa y probada con datos ficticios. Falta probarla con un cliente. Ver su [README](plantillas/portal-cliente/README.md). |

El [sistema de diseño](docs/DESIGN.md) parte de medidas tomadas en sitios de
referencia con [este método](docs/ingenieria-inversa/METODO.md).
