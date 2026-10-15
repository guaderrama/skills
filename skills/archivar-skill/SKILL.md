---
name: archivar-skill
description: "Archiva un skill en la biblioteca personal de Ivan (repo PÚBLICO guaderrama/skills, clon local ivan-skills) y lo sube a GitHub con su OK — copia el CONTENIDO real del skill (nunca enlaces), rechaza los privados (awwwards-effects, el pack de efectos, los del kit privado), pasa el barrido de secretos, regenera el README-índice y deja el commit listo. Usar cuando Ivan diga 'guarda este skill en mi biblioteca', 'archívalo en ivan-skills', 'agrega <skill> a la biblioteca', 'respalda este skill', o (EN) 'archive this skill', 'save to my skills library'. NO usar para: crear skills nuevos (skill-creator), mejorar uno existente (optimize-skill), ni propagar skills a un proyecto (sincronizar-template del template)."
---

# Archivar skill en la biblioteca

Biblioteca: `$IVAN_SKILLS_DIR` (por defecto `~/workspace/ivan-skills`), clon del repo **público** `guaderrama/skills`.
Lo que entra ahí queda publicado para siempre: **ante la duda, NO se archiva y se pregunta a Ivan.**

## Pasos

1. **Simula** con el script de este skill: `python3 -I scripts/archivar.py <ruta-o-nombre-del-skill>`.
   Copia el contenido real a una carpeta temporal y comprueba, sin tocar la biblioteca: que no sea privado ni del
   kit, que no tenga enlaces que salgan del skill, que no traiga nada del pack de efectos, y el barrido de secretos.
   - Código **3** (rechazado por política) o **1** (secretos o avisos): **para y repórtalo a Ivan.** Nunca lo saltes.
   - Si ya existía en la biblioteca, el script lista lo que cambia: enséñaselo a Ivan y pide OK para reemplazar.
2. **Aplica**: el mismo comando con `--aplicar` (reemplaza la carpeta entera, sin restos, y regenera el README).
   Si hubo avisos "revisar" que Ivan vio y aceptó, añade `--aceptar-avisos`.
3. **Terceros**: si el skill no es de Ivan, su licencia original (`LICENSE.txt`) va dentro de la carpeta y su
   origen (repo, commit, licencia) en una fila de `TERCEROS.md`.
4. **Commit con nombres exactos** (nunca `git add -A`): `git add skills/<n> README.md` (+ `TERCEROS.md`) y
   `git commit -m "skill: <n> (<origen>)"`.
5. **Barre lo que se va a subir**: `python3 -I scripts/barrido_secretos.py --git <biblioteca> --rango origin/main..HEAD`.
6. **Sube solo con OK explícito de Ivan** (el hook de git bloquea todo push sin la marca):
   `git pull --rebase origin main` y después `IVAN_ALLOW_PUSH=1 git push origin main`. Nunca `--force`.
7. **Reporta**: nombre, origen, SHA del commit y si quedó subido o esperando el OK.

Detalle (qué se rechaza y por qué, códigos de salida, lista privada, cómo añadir un formato):
`references/politica.md` y `references/barrido.md`.

## Reglas
- Los 9 skills del kit privado `ivan-web-studio` no se archivan aquí (su fuente es el kit); `--permitir-kit` solo
  con OK explícito de Ivan, y `awwwards-effects` nunca.
- `~/.claude/vps-inventory.md`, `~/.secrets/` y cualquier archivo de credenciales JAMÁS se archivan.
