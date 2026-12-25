# Catálogo de plantillas

Qué construir, en qué orden y por qué. Ordenado por lo que una PYME peruana
realmente contrata, no por dificultad técnica.

## Vocabulario, para que la propuesta no se malentienda

Estas palabras se usan como sinónimos en la calle y no lo son. Cuando un cliente
dice una, conviene confirmar cuál de estas quiere decir.

| Palabra | Qué es de verdad |
|---|---|
| **Sitio web** | Informativo. El visitante lee y se va. |
| **Landing page** | Una sola página con un solo objetivo medible. |
| **Portal** | Tiene sesión. Cada quien entra y ve **lo suyo**. |
| **Sistema** | Hace trabajar: registra, procesa, factura, reporta. |
| **Plataforma** | Un sistema que sirve a **varias empresas a la vez** (multi-tenant). |
| **CMS** | No es un producto: es el **módulo** donde el cliente edita su contenido. |
| **Microservicios** | No es un producto: es una forma de partir el backend. |
| **PWA** | No es un producto: es que la web se instale como app en el celular. |

## Orden de construcción

| # | Plantilla | Demanda | Ticket | Estado |
|---|---|---|---|---|
| 01 | Landing + corporativo | Altísima | Bajo-medio | En curso |
| 02 | Núcleo sobre el backend FastAPI existente (auth, multi-tenant, colas), según T-11 del 19 dic 2026 | Base de todo | — | Rebanadas 1 y 2 de 6 listas |
| 03 | Facturación electrónica SUNAT | Alta, obligatoria por ley | Medio-alto | Pendiente |
| 04 | [Portal del cliente](../plantillas/portal-cliente/README.md) | Media-alta | Medio-alto | Lista para probar con un cliente |
| 05 | Reservas y citas | Alta | Medio | Pendiente |
| 06 | E-commerce con pasarela peruana | Alta | Medio | Pendiente |
| 07 | Portafolio de un profesional | Por medir | Bajo | Lista para probar con un cliente |
| 08 | [Intranet](../plantillas/intranet/README.md) | Media | Medio-alto | Lista para probar con un cliente |
| 09 | [CRM](../plantillas/crm/README.md) | Por medir | Medio-alto | En revisión |

## Por qué este orden

**01 primero** porque es lo que más se vende, lo que más rápido se entrega y lo
que deja ver resultado al cliente en días. Financia el resto.

**02 antes que 03** porque autenticación, multi-tenant y colas son el cimiento de
las tres plantillas que siguen. Hacerlo después obliga a rehacerlas.

**03 es el diferenciador.** La facturación electrónica es obligatoria, casi nadie
la ofrece integrada y convierte un proyecto de una vez en una suscripción
mensual. Es la única de la lista que cambia el modelo de negocio.

**04 se apoya en 02**: usa su sesión, sus roles y su aislamiento, y añade solo lo que
ve un cliente. De ella sale `paquetes/panel`, la base de los demás sistemas con sesión.

## Lo que deliberadamente no está en la lista

- **Marketplace / P2P**: proyectos grandes, pocos clientes, mucho riesgo.
- **Intranet**: se vende bien pero cada una es distinta. La 08 reutiliza la entrada, los
  documentos y el motor de trámites; los flujos de aprobación se levantan con cada cliente.
- **LMS**: mercado real, pero compite con Moodle y Classroom gratis.

Mark pidió el 25 de diciembre de 2026 construir también marketplace e intranet, después
del portal. El riesgo de arriba sigue vigente: se entregan como punto de partida.
