---
name: archivar-skill
description: Archiva un skill en la biblioteca personal de Ivan (repo PÚBLICO guaderrama/skills, clon local ivan-skills) y la sube a GitHub — copia el skill, pasa barrido de secretos, regenera el README-índice y hace commit+push. Usar cuando Ivan diga 'guarda este skill en mi biblioteca', 'archívalo en ivan-skills', 'agrega <skill> a la biblioteca', 'respalda este skill', o (EN) 'archive this skill', 'save to my skills library'. NO usar para: crear skills nuevos (skill-creator), mejorar uno existente (optimize-skill), ni propagar skills a un proyecto (sincronizar-template del template).
---

# Archivar skill en la biblioteca

Biblioteca: la carpeta de `$IVAN_SKILLS_DIR` (por defecto `~/workspace/ivan-skills`), clon del repo **público** `guaderrama/skills`.

## Pasos

1. **Localiza el skill**: por nombre en `~/.claude/skills/<n>`, en el `.claude/skills/<n>` del proyecto actual, o la ruta que Ivan dé. Si existe en ambos, pregunta cuál versión.
2. **Barrido de secretos** sobre la copia a archivar: `python3 -I scripts/barrido_secretos.py <carpeta>` (script de
   este skill). Si sale con código 1, ABORTA y reporta (el script nunca muestra el valor, solo dónde está). Detecta
   los formatos reales de llaves (GitHub, Stripe, Telegram, URLs firmadas, Apify, Drive, "clave"/`KEY=`, llaves
   privadas, `.env`, IPs públicas, invisibles...); los avisos "revisar" (rutas internas, correos, IPs privadas)
   se le enseñan a Ivan antes de seguir. Detalle de patrones: `references/barrido.md`.
3. **Copia**: `cp -r` a `ivan-skills/skills/<n>/` (si ya existe, muestra `diff -rq` y pide OK para reemplazar).
4. **Regenera el índice**: `python3 tools/gen-readme.py` desde la raíz de la biblioteca.
5. **Sube**: `git add -A && git commit -m "skill: <n> (<origen>)" && git push origin main` (push normal — permitido).
6. **Reporta**: nombre, origen, SHA y recordatorio de licencia si el skill es de terceros (conservar atribución).

## Reglas
- El repo es PÚBLICO: el barrido de secretos es OBLIGATORIO e inapelable — ante la duda, NO se archiva y se pregunta a Ivan.
- El código fuente del pack Animmaster NUNCA entra (el skill awwwards-effects archivado solo lleva recetas/catálogo).
- `~/.claude/vps-inventory.md` y archivos de `~/.secrets/` JAMÁS se archivan.
