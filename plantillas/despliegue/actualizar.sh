#!/usr/bin/env bash
# Despliegue continuo: lo que entra en la rama, sube. Y si no levanta, vuelve.
#
# Sacado del portal de NinjaSec (py-00), donde despliega producción desde
# `main` y un staging desde `develop` con este mismo script.
#
# Lo lanza un temporizador de systemd cada pocos minutos (ver systemd/). Mira
# si la rama avanzó; si no, termina en un segundo sin escribir nada.
#
# POR QUÉ EL SERVIDOR TIRA Y NO LE EMPUJAN
#
# La alternativa es que GitHub Actions entre por SSH al servidor. Eso exige
# guardar una clave privada en los secretos del repositorio y abrir SSH a los
# rangos de GitHub. Tirando desde el servidor no hace falta ninguna de las
# dos: basta salida a internet y una clave de despliegue de solo lectura.
#
# LO QUE LO HACE SEGURO
#
# Si la versión nueva no levanta, VUELVE A LA ANTERIOR. Un despliegue continuo
# que deja el sitio caído es peor que no tenerlo: te enteras por un cliente.
#
# CONFIGURACIÓN
#
# Todo por variables, o por un archivo de entorno pasado como primer
# argumento (así lo usa la unidad de systemd con plantilla `@`):
#
#   PROYECTO                nombre del proyecto en Compose (obligatorio)
#   DESPLIEGUE_DESTINO      dónde está clonado el repositorio (obligatorio)
#   DESPLIEGUE_RAMA         rama que se sigue                (main)
#   DESPLIEGUE_DIR_COMPOSE  carpeta de los compose, relativa al repositorio (.)
#   DESPLIEGUE_ARCHIVOS     archivos compose, separados por espacios
#                           (compose.base.yml compose.app.yml)
#   DESPLIEGUE_ENV_FILE     .env que se pasa a Compose     (vacío: el de la carpeta)
#   DESPLIEGUE_CONTENEDORES contenedores que deben quedar «healthy»
#                           (vacío: todos los del proyecto que tengan healthcheck)
#   DESPLIEGUE_SALUD_URL    URL que debe responder 2xx      (vacío: no se mira)
#   DESPLIEGUE_ESPERA       segundos de margen para levantar (180)

set -euo pipefail

if [ $# -ge 1 ] && [ -n "$1" ]; then
    set -a
    # shellcheck disable=SC1090
    . "$1"
    set +a
fi

: "${PROYECTO:?Falta PROYECTO}"
: "${DESPLIEGUE_DESTINO:?Falta DESPLIEGUE_DESTINO}"
RAMA="${DESPLIEGUE_RAMA:-main}"
DIR_COMPOSE="${DESPLIEGUE_DIR_COMPOSE:-.}"
ARCHIVOS="${DESPLIEGUE_ARCHIVOS:-compose.base.yml compose.app.yml}"
CONTENEDORES="${DESPLIEGUE_CONTENEDORES:-}"
SALUD_URL="${DESPLIEGUE_SALUD_URL:-}"
ESPERA_SEGUNDOS="${DESPLIEGUE_ESPERA:-180}"

COMPOSE=(docker compose -p "$PROYECTO")
[ -n "${DESPLIEGUE_ENV_FILE:-}" ] && COMPOSE+=(--env-file "$DESPLIEGUE_ENV_FILE")
for archivo in $ARCHIVOS; do COMPOSE+=(-f "$archivo"); done

registro() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }

cd "$DESPLIEGUE_DESTINO"

# --------------------------------------------------------- ¿hay algo nuevo?

git fetch --quiet --prune origin "$RAMA"

ACTUAL=$(git rev-parse HEAD)
NUEVO=$(git rev-parse "origin/$RAMA")

if [ "$ACTUAL" = "$NUEVO" ]; then
    exit 0   # sin novedad y en silencio: esto corre cada pocos minutos
fi

registro "$RAMA avanzó: ${ACTUAL:0:7} -> ${NUEVO:0:7}"
git --no-pager log --oneline "$ACTUAL..$NUEVO" | sed 's/^/    /'

# ----------------------------------------------------- red de seguridad

# Los contenedores que se vigilan. Sin lista explícita, todos los del
# proyecto que declaran healthcheck: uno sin healthcheck no puede decir si
# está bien, así que no se le pregunta.
vigilados() {
    if [ -n "$CONTENEDORES" ]; then
        echo "$CONTENEDORES"
        return
    fi
    local id
    for id in $("${COMPOSE[@]}" ps -q 2>/dev/null); do
        if [ -n "$(docker inspect -f '{{if .State.Health}}x{{end}}' "$id" 2>/dev/null)" ]; then
            echo "$id"
        fi
    done
}

# OJO: el /health de Caddy lo responde Caddy sin mirar la aplicación. Por sí
# solo no prueba nada: una versión rota pasaría y no se revertiría. Por eso
# manda el estado de salud de cada contenedor, que ejecuta su propia prueba.
salud() {
    local c lista
    lista=$(vigilados)
    [ -n "$lista" ] || return 1   # nada que vigilar es sospechoso, no una aprobación
    for c in $lista; do
        [ "$(docker inspect -f '{{.State.Health.Status}}' "$c" 2>/dev/null)" = "healthy" ] || return 1
    done
    [ -z "$SALUD_URL" ] || curl -fsS -o /dev/null --max-time 5 "$SALUD_URL" 2>/dev/null
}

volver_atras() {
    registro "REVIRTIENDO a ${ACTUAL:0:7}"
    cd "$DESPLIEGUE_DESTINO"
    git reset --hard --quiet "$ACTUAL"
    cd "$DESPLIEGUE_DESTINO/$DIR_COMPOSE"
    "${COMPOSE[@]}" up -d --build 2>&1 | sed 's/^/    /'
    for _ in $(seq 1 24); do
        salud && { registro "revertido y de vuelta en línea"; return 0; }
        sleep 5
    done
    registro "CRÍTICO: ni la versión nueva ni la anterior levantan."
    registro "Hace falta mirarlo a mano:"
    registro "  cd $DESPLIEGUE_DESTINO/$DIR_COMPOSE && ${COMPOSE[*]} logs --tail 80"
    return 1
}

# ------------------------------------------------------------- desplegar

git merge --ff-only --quiet "origin/$RAMA" || {
    registro "ERROR: no se puede avanzar sin fusionar. Hay cambios locales en el servidor."
    registro "El servidor no debe tener cambios propios: revísalo con git status."
    exit 1
}

cd "$DESPLIEGUE_DESTINO/$DIR_COMPOSE"

# --build porque casi cualquier cambio toca una imagen. Compose reutiliza las
# capas que no cambiaron, así que lo habitual son segundos.
if ! "${COMPOSE[@]}" up -d --build 2>&1 | sed 's/^/    /'; then
    registro "la construcción falló"
    volver_atras
    exit 1
fi

registro "esperando a que responda..."
intentos=$(( ESPERA_SEGUNDOS / 5 ))
for _ in $(seq 1 "$intentos"); do
    if salud; then
        registro "OK: desplegado ${NUEVO:0:7}"
        # Las imágenes viejas se acumulan y llenan un disco pequeño en semanas.
        docker image prune -af --filter "until=168h" >/dev/null 2>&1 || true
        exit 0
    fi
    sleep 5
done

registro "no respondió en ${ESPERA_SEGUNDOS}s"
"${COMPOSE[@]}" logs --tail 40 2>&1 | sed 's/^/    /'
volver_atras
exit 1
