# Ingeniería inversa de sitios de referencia

Cómo sacar un sistema de diseño propio a partir de sitios que nos gustan, sin
copiarlos.

## La línea

Lo que se extrae es **el sistema de medidas y decisiones**. Lo que no se toca es
**el contenido y la identidad** de quien lo hizo.

| Se extrae | No se toca |
|---|---|
| Escala tipográfica (los tamaños y su razón de crecimiento) | Los titulares y textos de ellos |
| Interlineado y medida de línea | Su logotipo, marca y nombre |
| Paleta en valores medidos y el rol de cada color | Sus fotos e ilustraciones |
| Ritmo de espaciado (la cuadrícula) | Su código fuente |
| Radios de borde y su variación | Sus testimonios, cifras y clientes |
| Duración, curva y disparador de cada animación | Sus iconos propios |
| Orden y jerarquía de las secciones | Su dominio y sus marcas registradas |

Un sistema extraído se puede revender cien veces. Una página copiada no se puede
vender ni una.

## Procedimiento

### 1. Elegir de 2 a 4 referencias, no más

Más referencias no dan más criterio: dan un promedio sin carácter. Lo ideal son
tres sitios que compartan una virtud distinta cada uno. Por ejemplo: uno por su
tipografía, uno por su ritmo de secciones, uno por su movimiento.

Anotar para cada uno **qué se le envidia en una frase**. Si no se puede escribir
en una frase, esa referencia no aporta.

### 2. Medir, no mirar

A ojo se copia el aire, no el sistema. Se mide con la skill `antislop-pixel`, que
produce un `design.md` con valores reales, o abriendo el inspector y leyendo los
valores calculados.

Lo que hay que salir sabiendo de cada referencia:

- Los tamaños de letra que usa de verdad, y si crecen por una razón constante
- El interlineado de cuerpo y el de titulares
- Cuántos caracteres por línea tiene el texto corrido
- Los valores de espaciado que se repiten (casi siempre múltiplos de 4 u 8)
- Cuántos colores usa de verdad, y cuál aparece una sola vez
- El ancho máximo del contenido
- Qué se mueve, cuánto dura y con qué curva

### 3. Separar lo que es sistema de lo que es decoración

De lo medido, la mitad es estructura reutilizable y la otra mitad es decoración
de esa marca. La decoración se descarta. Lo que se queda es lo que responde a la
pregunta «¿por qué este valor y no otro?».

### 4. Escribir nuestro sistema, no el suyo

El resultado es un `design.md` propio con **nuestros** valores, que coinciden con
los suyos solo donde hay una razón. Cada decisión lleva una línea que dice por
qué. Si esa línea no se puede escribir, la decisión se vuelve a pensar.

### 5. Volcarlo a tokens

El `design.md` aprobado se convierte en `paquetes/tokens`. A partir de ahí el
sistema vive en el código y la referencia ya no hace falta.

## Archivos

Cada estudio vive en este directorio como `<nombre-del-sector>.md` y registra:
las referencias usadas y su fecha, lo medido, lo descartado y por qué, y el
sistema resultante.

| Estudio | Sector | Estado |
|---|---|---|
| [`servicios-ti-pymes.md`](servicios-ti-pymes.md) | Servicios de TI para pymes | Medido (Tailscale, Vercel, Culqi). [Sistema](../DESIGN.md) por aprobar |
