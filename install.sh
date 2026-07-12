#!/bin/bash
# Instala skills de la biblioteca en ~/.claude/skills/ de esta máquina.
# Uso: bash install.sh all | bash install.sh <skill> [<skill2> ...]
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.claude/skills"
mkdir -p "$DEST"
if [ "$1" = "all" ]; then LIST=$(ls "$HERE/skills"); else LIST="$@"; fi
[ -z "$LIST" ] && { echo "Uso: bash install.sh all | <skill>..."; exit 1; }
for s in $LIST; do
  [ -d "$HERE/skills/$s" ] || { echo "✗ no existe: $s"; continue; }
  cp -r "$HERE/skills/$s" "$DEST/"
  echo "✓ $s → $DEST/$s"
done
echo "Listo. Los skills quedan disponibles en la próxima sesión de Claude Code."
