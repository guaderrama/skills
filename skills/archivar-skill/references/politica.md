# Política de archivado — qué se rechaza y por qué

`scripts/archivar.py` decide con reglas fijas (no con el criterio del momento) qué puede entrar en la biblioteca
pública. Este documento explica cada regla para que Ivan sepa por qué algo se rechazó.

## Códigos de salida

| Código | Significa | Qué hacer |
|---|---|---|
| 0 | Listo (simulación correcta, aplicado, o idéntico a lo que ya había) | Seguir con el commit |
| 1 | El barrido encontró secretos, o hay avisos sin `--aceptar-avisos` | Parar y enseñárselo a Ivan |
| 2 | Error de uso (ruta inexistente, no es un skill, cambios sin commit en la biblioteca) | Corregir y repetir |
| 3 | Rechazado por política (ver abajo) | Parar y explicarle a Ivan el motivo |

## Qué se rechaza (código 3)

1. **Skills privados por nombre**: `awwwards-effects` lleva el catálogo y las recetas del pack de efectos comprado;
   la licencia del pack prohíbe redistribuir su código. No entra nunca, ni con permiso.
2. **Skills marcados**: cualquier carpeta con un archivo `.privado` en su raíz. Es la forma de proteger un skill
   nuevo sin tocar el script: `touch <skill>/.privado`.
3. **Skills del kit privado** (`ivan-web-studio`): los 9 de la lista del script, o cualquiera cuya ruta real esté en
   `ivan-web-studio*/skills/`. Su fuente de verdad es el kit (se instala con el `install.sh` del kit): copiarlos aquí
   crearía dos versiones que se separan con el tiempo y publicaría el kit. Con OK explícito de Ivan:
   `--permitir-kit`.
4. **Referencias al pack**: archivos que nombran su carpeta local, sus rutas internas, su variable de entorno o sus
   scripts de extracción/restauración.
5. **Código del pack**: si el pack está en la máquina (`--pack`, la variable de entorno del pack o su carpeta por
   defecto en `~/workspace/`), se compara cada archivo con el código de los 288 zips. Un archivo se rechaza si 8 o
   más de sus líneas largas (40+ caracteres) son idénticas a líneas propias del pack y son al menos el 25 % del
   archivo (o si el skill entero comparte 30+ líneas). Medido el 15/10/2026: los skills legítimos comparten como
   máximo 4 líneas (6,7 %, fragmentos típicos de three.js); un archivo del pack, aunque se reescriba la mitad,
   12-74 líneas (63-100 %). Si el pack no está, el script lo dice y solo aplica las reglas 1-4.
6. **Enlaces que salen del skill**: un enlace simbólico dentro del skill que apunta fuera (por ejemplo a
   `~/.secrets`) publicaría contenido ajeno. Los enlaces que apuntan DENTRO del skill se copian como archivos reales.
   Enlaces rotos, ciclos y archivos especiales también se rechazan.

## Cómo copia (por qué ya no quedan enlaces rotos)

- Antes se usaba `cp -r`, que copia un enlace como enlace: así llegaron a la biblioteca 9 skills que solo eran una
  ruta de este servidor y en cualquier otra máquina no existían.
- Ahora se copia el **contenido real** a una carpeta temporal, se revisa ahí, y con `--aplicar` se **reemplaza la
  carpeta entera** de la biblioteca (lo que ya no existe en el origen desaparece; no quedan restos).
- Se omiten `__pycache__`, `*.pyc`, `.DS_Store` y cualquier carpeta `.git` interna (con aviso).
- Si la carpeta de la biblioteca tiene cambios sin commit, `--aplicar` se niega (código 2) para no perderlos.
- El script nunca hace commit ni push.

## Variables de entorno

- `IVAN_SKILLS_DIR`: carpeta de la biblioteca (por defecto `~/workspace/ivan-skills`). También `--biblioteca DIR`.
- `CLAUDE_SKILLS_DIR`: dónde buscar un skill cuando se pasa solo su nombre (además de `~/.claude/skills` y
  `.claude/skills` del proyecto). Si hay dos versiones distintas, el script pide la ruta exacta.
- `ARCHIVAR_LISTA_PRIVADA`: lista privada de términos (ver `references/barrido.md`).
