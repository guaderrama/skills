# Skills de terceros: origen y licencias

Esta biblioteca redistribuye skills escritos por otras personas. Sus licencias (MIT y Apache-2.0) permiten copiarlos
y publicarlos **a condición de que el aviso de licencia viaje con la copia**. Por eso cada carpeta de tercero lleva
su `LICENSE.txt` original, copiado byte a byte del repositorio de origen, y esta tabla dice de dónde salió cada uno
(para poder actualizarlo o comprobarlo).

**Cómo se verificó (15/10/2026):** se clonó cada repositorio público y se comparó la huella git de cada archivo de la
copia con todo su historial. "Commit verificado" es un commit del origen en el que **todos** los archivos de la copia
son idénticos byte a byte. La licencia se tomó de ese mismo commit. `tests/test_licencias.py` comprueba que cada
carpeta con licencia aparece aquí y que su archivo coincide con la huella (sha256) anotada.

## Orígenes

| Origen | Licencia y titular | Commit verificado | Skills | Estado del origen hoy (15/10/2026) |
|---|---|---|---|---|
| [AgriciDaniel/claude-seo](https://github.com/AgriciDaniel/claude-seo) | MIT © 2026 agricidaniel | `25fda1d62dffe1d1dabd7739bc35a9151fad521e` (2026-03-12) | seo y 12 seo-* | Sigue activo (v2.4.2, 05/10/2026): nuestra copia es de marzo |
| [mattpocock/skills](https://github.com/mattpocock/skills) | MIT © 2026 Matt Pocock | `bd96a9f0c61405844acdaa8c891aaab961f57eeb` (2026-05-27) | caveman, diagnose, grill-me, improve-codebase-architecture, zoom-out | Retiró caveman (12/06) y zoom-out (17/06); diagnose ahora es diagnosing-bugs; grill-me e improve-codebase-architecture cambiaron |
| [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | MIT © 2026 Julius Brussee (licencia vigente en esa fecha) | `c2ed24b3e5d412cd0c25197b2bc9af587621fd99` (2026-04-15) | caveman (origen del texto que adaptó mattpocock) | Pasó a Apache-2.0 el 24/09/2026; no afecta a la versión de abril |
| [freshtechbro/claudedesignskills](https://github.com/freshtechbro/claudedesignskills) | MIT © 2025 Claude Skills Project | `1da73febff0c3e1dfefc07f8a5ef8f7d1dfdb6cd` (2025-11-19) | threejs-webgl, lightweight-3d-effects, lottie-animations, blender-web-pipeline | Sin cambios desde entonces |
| [anthropics/skills](https://github.com/anthropics/skills) | Apache-2.0 (Anthropic) | `53048666b05b4799081517d00e09e0a2dd688678` (2026-09-01) | frontend-design | Lo reescribió el 03/09/2026 (`41bbe19`): actualizarlo es una decisión aparte |

**caveman** tiene dos avisos: su texto viene de mattpocock/skills, que a su vez lo adaptó del original de Julius
Brussee (14 líneas no vacías idénticas, entre ellas "Respond terse like smart caveman. All technical substance stay. Only fluff
die."). Por eso lleva `LICENSE.txt` (Matt Pocock) y `LICENSE-ORIGEN.txt` (Julius Brussee).

## Una fila por skill

La columna de licencia muestra los 12 primeros caracteres del sha256 del archivo. Cambios locales: ninguno en el
contenido de los skills; solo se añadieron los archivos de licencia y, en los cuatro de claudedesignskills, el
marcador `.ivan-web-studio-extra` (2 líneas que deja el instalador del kit).

| Skill | Ruta en el origen | Licencia | Archivos de licencia (sha256) |
|---|---|---|---|
| seo | `seo/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-audit | `skills/seo-audit/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-competitor-pages | `skills/seo-competitor-pages/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-content | `skills/seo-content/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-geo | `skills/seo-geo/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-hreflang | `skills/seo-hreflang/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-images | `skills/seo-images/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-page | `skills/seo-page/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-plan | `skills/seo-plan/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-programmatic | `skills/seo-programmatic/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-schema | `skills/seo-schema/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-sitemap | `skills/seo-sitemap/` | MIT | LICENSE.txt `a42b3b0253ce` |
| seo-technical | `skills/seo-technical/` | MIT | LICENSE.txt `a42b3b0253ce` |
| caveman | `skills/productivity/caveman/` | MIT | LICENSE.txt `0e7ac423bf2c`, LICENSE-ORIGEN.txt `5eb826cd0315` |
| diagnose | `skills/engineering/diagnose/` | MIT | LICENSE.txt `0e7ac423bf2c` |
| grill-me | `skills/productivity/grill-me/` | MIT | LICENSE.txt `0e7ac423bf2c` |
| improve-codebase-architecture | `skills/engineering/improve-codebase-architecture/` | MIT | LICENSE.txt `0e7ac423bf2c` |
| zoom-out | `skills/engineering/zoom-out/` | MIT | LICENSE.txt `0e7ac423bf2c` |
| threejs-webgl | `.claude/skills/threejs-webgl/` | MIT | LICENSE.txt `ce2998ef766b` |
| lightweight-3d-effects | `.claude/skills/lightweight-3d-effects/` | MIT | LICENSE.txt `ce2998ef766b` |
| lottie-animations | `.claude/skills/lottie-animations/` | MIT | LICENSE.txt `ce2998ef766b` |
| blender-web-pipeline | `.claude/skills/blender-web-pipeline/` | MIT | LICENSE.txt `ce2998ef766b` |
| frontend-design | `skills/frontend-design/` | Apache-2.0 | LICENSE.txt `0d542e0c8804` |

## Skills propios

`archivar-skill`, `auditoria-vps`, `design` (hecho con Codex) y `storm-research` son de Ivan y no llevan licencia de
terceros. Hoy no tienen ninguna licencia declarada (eso significa "todos los derechos reservados", aunque el repo
sea público); elegir una es decisión de Ivan.

## Al archivar un skill de terceros

`archivar-skill` avisa si un skill trae licencia y no aparece aquí. Añade su fila con el commit del origen y la
huella (`sha256sum <skill>/LICENSE.txt`), y corre `python3 -I tests/test_licencias.py`.
