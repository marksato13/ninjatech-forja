#!/bin/sh
# Prueba la verificación de respaldar.sh: un respaldo sano pasa; uno
# truncado, uno corrupto y uno demasiado pequeño se rechazan.

set -eu

AQUI=$(cd "$(dirname "$0")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

falla() { echo "FALLÓ: $*" >&2; exit 1; }

RESPALDO_SOLO_FUNCIONES=1
RESPALDO_MINIMO_BYTES=100
export RESPALDO_SOLO_FUNCIONES RESPALDO_MINIMO_BYTES
# shellcheck disable=SC1091
. "$AQUI/../respaldos/respaldar.sh"

relleno() { i=0; while [ $i -lt 400 ]; do echo "INSERT INTO t VALUES ($i, 'fila de prueba numero $i');"; i=$((i+1)); done; }

{ relleno; echo "-- PostgreSQL database dump complete"; } | gzip -9 > "$TMP/sano.sql.gz"
verificar "$TMP/sano.sql.gz" >/dev/null || falla "rechazó un respaldo sano"
echo "ok 1 - un respaldo sano pasa"

relleno | gzip -9 > "$TMP/truncado.sql.gz"
if verificar "$TMP/truncado.sql.gz" >/dev/null 2>&1; then falla "aceptó uno truncado"; fi
echo "ok 2 - uno sin la marca de cierre se rechaza"

head -c 2000 /dev/urandom > "$TMP/corrupto.sql.gz"
if verificar "$TMP/corrupto.sql.gz" >/dev/null 2>&1; then falla "aceptó uno corrupto"; fi
echo "ok 3 - uno corrupto se rechaza"

echo "-- PostgreSQL database dump complete" | gzip > "$TMP/chico.sql.gz"
if verificar "$TMP/chico.sql.gz" >/dev/null 2>&1; then falla "aceptó uno demasiado pequeño"; fi
echo "ok 4 - uno demasiado pequeño se rechaza"

echo "todas las pruebas de respaldar.sh pasaron"
