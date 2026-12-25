# Portafolio profesional

Portafolio de una persona en una página. El contenido vive en `contenido/portafolio.json` y ella misma lo edita con un formulario. Un solo contenido, seis diseños.

| Diseño | Idea | Encaja con |
|---|---|---|
| `carta` | Se lee como una carta firmada; el contacto queda al lado | Psicología, docencia, abogacía |
| `consulta` | Empieza por lo que necesita quien visita | Psicología y salud |
| `ficha` | Compara trabajos en una tabla antes de describirlos | Ingeniería, desarrollo |
| `corte` | Planta las obras por año sobre el corte de un terreno | Ingeniería civil |
| `lamina` | Un dibujo o foto grande por proyecto, con su cajetín | Arquitectura, fotografía |
| `indice` | Lista de nombres que se abre sin salir de la página | Arquitectura, diseño |

Los ejemplos son ficticios y los dibujos son propios.

## Ver los seis

Desde la raíz del repo:

```sh
pnpm install
pnpm --filter portafolio-profesional galeria
npx serve plantillas/portafolio-profesional/galeria
```

## Hacer uno

1. Copia esta carpeta a un repositorio nuevo, uno por persona. Funciona sola, sin el resto de la Forja.
2. Rellena `contenido/portafolio.json`, elige `diseno` y quita `"ejemplo": true`. Mientras esté, la página avisa de que es ficticia y pide a los buscadores que no la indexen.
3. Borra lo que solo sirve a la plantilla: `contenido/ejemplos`, `contenido/contenido.prueba.ts`, `public/ejemplos` y `scripts`.
4. `pnpm install`, `pnpm typecheck` y `pnpm build`. La web queda en `out/`.

## Que la persona lo edite

El editor es [Pages CMS](https://pagescms.org/docs/). Entra con su correo, sin cuenta de GitHub.

1. Entra a [app.pagescms.org](https://app.pagescms.org) con la cuenta de GitHub dueña del repositorio e instálalo **solo en ese repositorio**.
2. En **Collaborators**, invita a la persona por correo.
3. Configura el alojamiento para que construya con cada cambio en la rama principal.

`.pages.yml` define el formulario. Si un dato está mal, la construcción se detiene con el campo y el motivo, y sigue publicada la versión anterior. La persona no ve ese aviso: configura que te llegue a ti.

## Decisiones

- **Sin campo para testimonios.** En salud exponen a pacientes y en lo demás no se comprueban.
- **Cada trabajo dice función y estado.** Una obra en equipo no parece propia ni un render parece construido.
- **El acento se comprueba.** Con menos de 4,5:1 de contraste, no construye.
- **Se aparta de `docs/DESIGN.md` a propósito.** Ese sistema es de webs de empresa; aquí la identidad es de la persona.
- **Casi sin movimiento.** Solo responde el botón al pulsarlo.
