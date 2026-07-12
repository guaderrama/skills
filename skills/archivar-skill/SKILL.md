---
name: archivar-skill
description: Archiva un skill en la biblioteca personal de Ivan (repo privado ivan-skills) y la sube a GitHub — copia el skill, pasa barrido de secretos, regenera el README-índice y hace commit+push. Usar cuando Ivan diga 'guarda este skill en mi biblioteca', 'archívalo en ivan-skills', 'agrega <skill> a la biblioteca', 'respalda este skill', o (EN) 'archive this skill', 'save to my skills library'. NO usar para: crear skills nuevos (skill-creator), mejorar uno existente (optimize-skill), ni propagar skills a un proyecto (sincronizar-template del template).
---

# Archivar skill en la biblioteca

Biblioteca: `/config/workspace/ivan-skills` (repo privado `guaderrama/skills`).

## Pasos

1. **Localiza el skill**: por nombre en `~/.claude/skills/<n>`, en el `.claude/skills/<n>` del proyecto actual, o la ruta que Ivan dé. Si existe en ambos, pregunta cuál versión.
2. **Barrido de secretos** sobre la copia a archivar (ABORTA y reporta si aparece algo):
   - IPs con pinta de servidor (`[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+` fuera de ejemplos 127.0.0.1/0.0.0.0)
   - tokens (`github_pat_|ghp_|sk-|sk_live|AKIA|sbp_|sb_secret`), claves `.env`, rutas `~/.ssh`
   - caracteres invisibles zero-width/bidi (`grep -rlP '[\x{200B}-\x{200D}\x{FEFF}\x{202A}-\x{202E}]'`)
3. **Copia**: `cp -r` a `ivan-skills/skills/<n>/` (si ya existe, muestra `diff -rq` y pide OK para reemplazar).
4. **Regenera el índice**: `python3 tools/gen-readme.py` desde la raíz de la biblioteca.
5. **Sube**: `git add -A && git commit -m "skill: <n> (<origen>)" && git push origin main` (push normal — permitido).
6. **Reporta**: nombre, origen, SHA y recordatorio de licencia si el skill es de terceros (conservar atribución).

## Reglas
- El repo es PÚBLICO: el barrido de secretos es OBLIGATORIO e inapelable — ante la duda, NO se archiva y se pregunta a Ivan.
- El código fuente del pack Animmaster NUNCA entra (el skill awwwards-effects archivado solo lleva recetas/catálogo).
- `~/.claude/vps-inventory.md` y archivos de `~/.secrets/` JAMÁS se archivan.
