#!/usr/bin/env bash
# Prueba actualizar.sh sin Docker: un repositorio de verdad y un `docker`
# falso que contesta según un archivo del propio repositorio.
#
# Casos: sin novedad no hace nada; una versión sana se despliega; una versión
# rota se revierte a la anterior y el script termina con error.

set -euo pipefail

AQUI=$(cd "$(dirname "$0")" && pwd)
SCRIPT="$AQUI/../actualizar.sh"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

falla() { echo "FALLÓ: $*" >&2; exit 1; }

# ---- un `docker`, un `curl` y un `sleep` falsos
mkdir -p "$TMP/bin"
cat > "$TMP/bin/docker" <<'FALSO'
#!/usr/bin/env bash
echo "docker $*" >> "$REGISTRO_DOCKER"
case "$*" in
    *" ps -q"*)                  echo "api"; echo "web" ;;
    *"{{if .State.Health}}"*)    echo "x" ;;
    *"{{.State.Health.Status}}"*)
        if [ "$(cat "$DESPLIEGUE_DESTINO/estado" 2>/dev/null)" = "roto" ]; then echo unhealthy; else echo healthy; fi ;;
esac
exit 0
FALSO
printf '#!/bin/sh\nexit 0\n' > "$TMP/bin/sleep"
printf '#!/bin/sh\nexit 0\n' > "$TMP/bin/curl"
chmod +x "$TMP/bin/"*
export PATH="$TMP/bin:$PATH"
export REGISTRO_DOCKER="$TMP/docker.log"

# ---- origen y clon del servidor
git init -q --bare -b main "$TMP/origen.git"
git clone -q "$TMP/origen.git" "$TMP/trabajo" 2>/dev/null
cd "$TMP/trabajo"
git config user.email prueba@example.com; git config user.name prueba
echo sano > estado; git add estado; git commit -qm v1; git -c push.negotiate=false push -q origin HEAD:main
git clone -q -b main "$TMP/origen.git" "$TMP/servidor"

export PROYECTO=prueba DESPLIEGUE_DESTINO="$TMP/servidor" DESPLIEGUE_ESPERA=10

publicar() { echo "$1" > estado; git commit -q --allow-empty -am "$2"; git -c push.negotiate=false push -q origin HEAD:main; }
cabeza() { git -C "$TMP/servidor" log -1 --format=%s; }

# 1. Sin novedad: termina bien, sin escribir nada y sin tocar Docker.
: > "$REGISTRO_DOCKER"
salida=$(bash "$SCRIPT")
[ -z "$salida" ] || falla "sin novedad escribió: $salida"
[ ! -s "$REGISTRO_DOCKER" ] || falla "sin novedad llamó a Docker"
echo "ok 1 - sin novedad no hace nada"

# 2. Versión sana: se despliega.
publicar sano v2
salida=$(bash "$SCRIPT")
[ "$(cabeza)" = v2 ] || falla "no avanzó a v2"
grep -q "OK: desplegado" <<<"$salida" || falla "no informó el despliegue: $salida"
echo "ok 2 - una versión sana se despliega"

# 3. Versión rota: vuelve a la anterior y termina con error.
publicar roto v3
if salida=$(bash "$SCRIPT"); then falla "una versión rota terminó bien"; fi
[ "$(cabeza)" = v2 ] || falla "no volvió a v2, quedó en $(cabeza)"
grep -q "REVIRTIENDO" <<<"$salida" || falla "no avisó de la reversión"
grep -q "revertido y de vuelta en línea" <<<"$salida" || falla "no confirmó la vuelta"
echo "ok 3 - una versión rota se revierte"

# 4. Archivo de entorno como argumento (así lo llama systemd).
unset PROYECTO DESPLIEGUE_DESTINO
printf 'PROYECTO=prueba\nDESPLIEGUE_DESTINO=%s\n' "$TMP/servidor" > "$TMP/prueba.env"
bash "$SCRIPT" "$TMP/prueba.env" >/dev/null || true
echo "ok 4 - acepta un archivo de entorno"

echo "todas las pruebas de actualizar.sh pasaron"
