#!/bin/bash
# Corre todas las pruebas de la biblioteca (sin red, sin credenciales, sin tocar ~/.claude).
# Úsalo después de clonar en otra máquina o antes de subir cambios: bash tests/correr.sh
# Los temporales van a $TMPDIR (o /tmp) y cada prueba borra los suyos.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
fallos=0
for t in tests/test_*.py; do
  echo "### $t"
  if ! python3 -I "$t"; then
    fallos=$((fallos + 1))
  fi
done
if [ "$fallos" -eq 0 ]; then
  echo "Todas las pruebas pasaron."
else
  echo "Fallaron $fallos archivo(s) de pruebas."
  exit 1
fi
