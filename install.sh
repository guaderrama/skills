#!/bin/bash
# Instala skills de la biblioteca copiándolos (no enlaza) en Claude Code, Codex o ambos.
#
# Uso:
#   bash install.sh all                          # todos, en Claude (como siempre)
#   bash install.sh <skill> [<skill2> ...]       # solo esos
#   bash install.sh --target codex|both all      # también Codex (forma corta: bash install.sh both all)
# Opciones:
#   --forzar   reemplaza un skill instalado que es distinto (guarda antes una copia de respaldo)
#   --simular  dice qué haría, sin tocar nada
# Destinos (variables de entorno):
#   Claude: $CLAUDE_SKILLS_DIR   (por defecto ~/.claude/skills)
#   Codex:  $CODEX_HOME/skills   (por defecto ~/.codex/skills)
#
# Por qué copia y no mezcla: si un skill ya está instalado y es distinto (editado a mano o de
# otra versión), NO se toca sin --forzar; con --forzar se reemplaza la carpeta entera (sin restos
# de la versión anterior). Los skills que en la biblioteca son enlaces (los 9 del kit privado
# ivan-web-studio) no se instalan desde aquí: en otra máquina quedarían como enlaces rotos.
#
# Salida: 0 = todo instalado o ya al día · 2 = algún skill pedido no existe o no es portable ·
#         3 = conflictos (algo instalado es distinto y no se tocó)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
TARGET="claude"
FORZAR=0
SIMULAR=0
NOMBRES=()

uso() {
  echo "Uso: bash install.sh [--target claude|codex|both] [--forzar] [--simular] all | <skill> [<skill2> ...]" >&2
  exit 1
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --target) [ "$#" -ge 2 ] || uso; TARGET="$2"; shift 2 ;;
    --target=*) TARGET="${1#--target=}"; shift ;;
    --forzar) FORZAR=1; shift ;;
    --simular) SIMULAR=1; shift ;;
    -h|--help) awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"; exit 0 ;;
    -*) echo "Opción desconocida: $1" >&2; uso ;;
    *) NOMBRES+=("$1"); shift ;;
  esac
done
# Forma corta (la que propuso el PR #1): el primer nombre es el destino.
if [ "${#NOMBRES[@]}" -gt 0 ]; then
  case "${NOMBRES[0]}" in
    claude|codex|both) TARGET="${NOMBRES[0]}"; NOMBRES=("${NOMBRES[@]:1}") ;;
  esac
fi
case "$TARGET" in claude|codex|both) ;; *) echo "Destino no válido: $TARGET" >&2; uso ;; esac
[ "${#NOMBRES[@]}" -gt 0 ] || uso

DESTINOS=()
case "$TARGET" in
  claude) DESTINOS=("${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}") ;;
  codex) DESTINOS=("${CODEX_HOME:-$HOME/.codex}/skills") ;;
  both) DESTINOS=("${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}" "${CODEX_HOME:-$HOME/.codex}/skills") ;;
esac

TODOS=0
if [ "${NOMBRES[0]}" = "all" ]; then
  TODOS=1
  NOMBRES=()
  for p in "$HERE"/skills/*; do
    [ -e "$p" ] || [ -L "$p" ] || continue
    NOMBRES+=("$(basename "$p")")
  done
fi

ERRORES=0
CONFLICTOS=0
SELLO="$(date +%Y%m%d-%H%M%S)"
PREFIJO=""
[ "$SIMULAR" -eq 1 ] && PREFIJO="(simulación) "

copiar() {  # copiar <origen> <destino-final> : copia a una carpeta temporal y la mueve de una vez
  local origen="$1" final="$2" tmp
  tmp="$(mktemp -d "$(dirname "$final")/.instalando-$(basename "$final").XXXXXX")"
  if ! cp -R "$origen/." "$tmp/"; then
    rm -rf -- "$tmp"
    return 1
  fi
  mv -- "$tmp" "$final"
}

instalar_en() {  # instalar_en <skill> <carpeta-destino>
  local s="$1" dest="$2" src="$HERE/skills/$1" final="$2/$1"
  if [ -L "$final" ]; then
    if [ "$(readlink -f -- "$final")" = "$(readlink -f -- "$src")" ]; then
      echo "= $s: ya enlazado a esta biblioteca ($final)"
    else
      echo "⚠ $s: en $dest hay un ENLACE (probablemente del kit u otra instalación); no se toca."
      CONFLICTOS=$((CONFLICTOS + 1))
    fi
    return 0
  fi
  if [ -e "$final" ]; then
    if [ -d "$final" ] && diff -rq -- "$src" "$final" >/dev/null 2>&1; then
      echo "= $s: ya instalado e idéntico en $dest"
      return 0
    fi
    if [ "$FORZAR" -ne 1 ]; then
      echo "⚠ $s: ya existe en $dest y es distinto; no se toca (usa --forzar para reemplazarlo; se guarda copia)."
      diff -rq -- "$src" "$final" 2>/dev/null | head -n 5 | sed 's/^/    /' || true
      CONFLICTOS=$((CONFLICTOS + 1))
      return 0
    fi
    local respaldo="${dest%/}.respaldos/$s-$SELLO"
    echo "${PREFIJO}↻ $s: se reemplaza en $dest; la versión anterior queda en $respaldo"
    if [ "$SIMULAR" -eq 0 ]; then
      mkdir -p -- "$(dirname "$respaldo")"
      mv -- "$final" "$respaldo"
      copiar "$src" "$final"
    fi
    return 0
  fi
  echo "${PREFIJO}✓ $s → $final"
  if [ "$SIMULAR" -eq 0 ]; then
    mkdir -p -- "$dest"
    copiar "$src" "$final"
  fi
}

for s in "${NOMBRES[@]}"; do
  if ! [[ "$s" =~ ^[a-z0-9][a-z0-9._-]*$ ]] || [[ "$s" == *..* ]]; then
    echo "✗ nombre de skill no válido: $s"
    ERRORES=$((ERRORES + 1))
    continue
  fi
  src="$HERE/skills/$s"
  if [ -L "$src" ]; then
    echo "· $s: en esta biblioteca es solo un enlace (viene del kit privado ivan-web-studio); instálalo con el install.sh del kit."
    [ "$TODOS" -eq 1 ] || ERRORES=$((ERRORES + 1))
    continue
  fi
  if [ ! -f "$src/SKILL.md" ]; then
    echo "✗ no existe: $s"
    ERRORES=$((ERRORES + 1))
    continue
  fi
  if [ -n "$(find "$src" -type l -print -quit)" ]; then
    echo "✗ $s contiene enlaces simbólicos; no se instala (en otra máquina quedarían rotos)."
    ERRORES=$((ERRORES + 1))
    continue
  fi
  for d in "${DESTINOS[@]}"; do
    instalar_en "$s" "$d"
  done
done

echo "Listo. Reinicia la sesión de Claude Code o de Codex para que carguen los skills."
[ "$CONFLICTOS" -eq 0 ] || { echo "Hubo $CONFLICTOS conflicto(s): no se tocaron (revisa arriba o usa --forzar)."; exit 3; }
[ "$ERRORES" -eq 0 ] || exit 2
exit 0
