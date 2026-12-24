# Kit de despliegue

Lo que cualquier proyecto necesita para estar en un servidor propio:
HTTPS, base de datos con respaldos verificados y despliegue continuo que
vuelve atrás solo si la versión nueva no levanta.

Sale del portal de NinjaSec (`py-00`), donde despliega producción desde
`main` y un staging desde `develop`. Aquí está sin nada de NinjaSec: el
nombre del proyecto, el dominio y los servicios llegan por variables. Es el
primer paso de la tarea T-32 (sacar el portal como plantilla); el análisis
de qué se reutiliza está en `DOCUMENTOS/ESTRATEGIA/11-PORTAL-REUTILIZABLE.md`
de `py-00`.

## Qué trae

| Archivo | Qué hace |
|---|---|
| `compose.base.yml` | Caddy, PostgreSQL 16 sin puerto publicado y un contenedor de respaldos |
| `compose.app.ejemplo.yml` | Ejemplo de la parte de cada proyecto: su API y su web, cada una con healthcheck |
| `Caddyfile` | HTTPS automático, cabeceras OWASP, `/api/*` a la API y el resto a la web |
| `actualizar.sh` | Despliega si la rama avanzó y revierte si no queda sano |
| `systemd/despliegue@.service` y `.timer` | Lo lanzan cada 5 minutos, una instancia por proyecto |
| `respaldos/respaldar.sh` | `pg_dump` diario, verificado, y limpieza solo tras un respaldo bueno |
| `.env.example`, `systemd/despliegue.env.example` | Las variables que hay que rellenar |
| `pruebas/` | Pruebas de los dos scripts, sin Docker. Corren en el CI |

## Cómo se usa en un proyecto

1. Copia esta carpeta en el repositorio del proyecto, por ejemplo como `infra/`.
2. Copia `compose.app.ejemplo.yml` como `compose.app.yml` y pon tus servicios.
   Cada uno necesita un `healthcheck` real: es lo que decide si el despliegue
   quedó bien.
3. En el servidor, clona el repositorio con una clave de despliegue **de solo
   lectura** y crea el `.env` desde `.env.example` con contraseñas nuevas.
4. Instala el temporizador:

   ```bash
   sudo install -D -m 755 infra/actualizar.sh /opt/despliegue/actualizar.sh
   sudo install -D -m 600 infra/systemd/despliegue.env.example /etc/despliegue/miproyecto.env
   # edita /etc/despliegue/miproyecto.env
   sudo cp infra/systemd/despliegue@.service infra/systemd/despliegue@.timer /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now despliegue@miproyecto.timer
   ```

5. Mira el registro con `journalctl -u despliegue@miproyecto -f`.

Varios proyectos en el mismo servidor: una instancia del temporizador y un
`.env` por proyecto, y un solo Caddy que sirve los demás dominios con
archivos en `sitios/`.

## Las tres reglas que lo hacen seguro

- **El servidor tira, no le empujan.** No hace falta guardar una clave SSH en
  GitHub ni abrir SSH a internet.
- **Si no levanta, vuelve.** El `/health` de Caddy no cuenta, porque lo
  responde Caddy aunque la aplicación esté rota. Cuentan los healthchecks de
  los contenedores.
- **Un respaldo no verificado no cuenta.** Cada volcado se comprueba (gzip
  íntegro, tamaño mínimo y la marca de cierre de `pg_dump`) y los antiguos
  solo se borran después de un respaldo bueno.

## Lo que todavía no trae

- Staging que siga `develop`. En `py-00` existe; se añade aquí cuando haga
  falta en un segundo proyecto.
- Respaldos fuera del servidor. Hoy quedan en el mismo disco: protegen de
  un error, no de perder la máquina.

## Pruebas

```bash
bash pruebas/probar_actualizar.sh
sh pruebas/probar_respaldo.sh
```
