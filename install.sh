#!/bin/bash
# Instala skills de la biblioteca para Claude Code, Codex o ambos.
# Uso:
#   bash install.sh all                         # Claude (compatibilidad)
#   bash install.sh claude all
#   bash install.sh codex <skill> [<skill2> ...]
#   bash install.sh both all
set -e

HERE="$(cd "$(dirname "$0")" && pwd)"
TARGET="claude"

case "${1:-}" in
  claude|codex|both)
    TARGET="$1"
    shift
    ;;
esac

[ "$#" -gt 0 ] || {
  echo "Uso: bash install.sh [claude|codex|both] all | <skill>..."
  exit 1
}

if [ "$1" = "all" ]; then
  LIST=$(ls "$HERE/skills")
else
  LIST="$*"
fi

install_to() {
  skill_name="$1"
  destination="$2"
  mkdir -p "$destination"
  cp -R "$HERE/skills/$skill_name" "$destination/"
  echo "✓ $skill_name → $destination/$skill_name"
}

for s in $LIST; do
  [ -d "$HERE/skills/$s" ] || {
    echo "✗ no existe o no es portable: $s"
    continue
  }

  case "$TARGET" in
    claude)
      install_to "$s" "$HOME/.claude/skills"
      ;;
    codex)
      install_to "$s" "$HOME/.codex/skills"
      ;;
    both)
      install_to "$s" "$HOME/.claude/skills"
      install_to "$s" "$HOME/.codex/skills"
      ;;
  esac
done

echo "Listo. Reinicia la sesión del agente para cargar los skills."
