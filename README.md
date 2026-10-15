# Biblioteca de skills de Ivan

> Repo **público**. 36 skills · actualizado 2026-10-15.
> Instalar en una máquina: `bash install.sh all` (o `bash install.sh <skill>`); para Codex o ambos: `--target codex|both`. Destinos: `$CLAUDE_SKILLS_DIR` (por defecto `~/.claude/skills`) y `$CODEX_HOME/skills`. No pisa lo ya instalado si es distinto (para reemplazarlo: `--forzar`, guarda copia; para ver qué haría: `--simular`).
> Archivar uno nuevo: dile a Claude "guarda este skill en mi biblioteca" (skill archivar-skill).
> Comprobar la biblioteca (sin red ni credenciales): `bash tests/correr.sh`.

⚠️ **Reglas**: el repo es público — cero secretos, IPs, rutas internas o datos de clientes · el código del pack Animmaster nunca entra · los skills de terceros conservan su licencia y su atribución.

## 3d-y-media (4)

| Skill | Qué hace |
|---|---|
| [blender-web-pipeline](skills/blender-web-pipeline/SKILL.md) | Blender to web export workflows for 3D models and animations. Use this skill when exporting Blender models to glTF for web, optimizing 3D assets for T… |
| [lightweight-3d-effects](skills/lightweight-3d-effects/SKILL.md) | Lightweight 3D effects for decorative elements and micro-interactions using Zdog, Vanta.js, and Vanilla-Tilt.js. Use this skill when adding pseudo-3D … |
| [lottie-animations](skills/lottie-animations/SKILL.md) | After Effects animation rendering for web and React applications. Use this skill when implementing Lottie animations, JSON vector animations, interact… |
| [threejs-webgl](skills/threejs-webgl/SKILL.md) | Comprehensive skill for Three.js 3D web development. Use this skill when building interactive 3D scenes, WebGL/WebGPU applications, product configurat… |

## ingenieria (8)

| Skill | Qué hace |
|---|---|
| [archivar-skill](skills/archivar-skill/SKILL.md) | Archiva un skill en la biblioteca personal de Ivan (repo PÚBLICO guaderrama/skills, clon local ivan-skills) y lo sube a GitHub con su OK — copia el CO… |
| [caveman](skills/caveman/SKILL.md) | Ultra-compressed communication mode. Cuts token usage ~75% by dropping filler, articles, and pleasantries while keeping full technical accuracy. Use w… |
| [design](skills/design/SKILL.md) | Use when the user invokes $design or /design, requests interface exploration or multiple UI directions, asks to critique or refine a product design, n… |
| [diagnose](skills/diagnose/SKILL.md) | Disciplined diagnosis loop for hard bugs and performance regressions. Reproduce → minimise → hypothesise → instrument → fix → regression-test. Use whe… |
| [frontend-design](skills/frontend-design/SKILL.md) | Guidance for distinctive, intentional visual design when building new UI or reshaping an existing one. Helps with aesthetic direction, typography, and… |
| [grill-me](skills/grill-me/SKILL.md) | Interview the user relentlessly about a plan or design until reaching shared understanding, resolving each branch of the decision tree. Use when user … |
| [improve-codebase-architecture](skills/improve-codebase-architecture/SKILL.md) | Find deepening opportunities in a codebase, informed by the domain language in CONTEXT.md and the decisions in docs/adr/. Use when the user wants to i… |
| [zoom-out](skills/zoom-out/SKILL.md) | Tell the agent to zoom out and give broader context or a higher-level perspective. Use when you're unfamiliar with a section of code or need to unders… |

## investigacion (1)

| Skill | Qué hace |
|---|---|
| [storm-research](skills/storm-research/SKILL.md) | Briefing HTML de investigación multi-perspectiva VERIFICADA (STORM adaptado, ~11-14 agentes por corrida) — sub-preguntas, 5 lentes expertos adaptados … |

## operaciones (1)

| Skill | Qué hace |
|---|---|
| [auditoria-vps](skills/auditoria-vps/SKILL.md) | Auditoria completa de todos los VPS de Hostinger: salud del sistema, seguridad, contenedores Docker, code-servers, procesos zombie, cron jobs, URLs, S… |

## seo-geo (14)

| Skill | Qué hace |
|---|---|
| [seo](skills/seo/SKILL.md) | Comprehensive SEO analysis for any website or business type. Performs full site audits, single-page deep analysis, technical SEO checks (crawlability,… |
| [seo-audit](skills/seo-audit/SKILL.md) | Full website SEO audit with parallel subagent delegation. Crawls up to 500 pages, detects business type, delegates to 6 specialists, generates health … |
| [seo-competitor-pages](skills/seo-competitor-pages/SKILL.md) | Generate SEO-optimized competitor comparison and alternatives pages. Covers "X vs Y" layouts, "alternatives to X" pages, feature matrices, schema mark… |
| [seo-content](skills/seo-content/SKILL.md) | Content quality and E-E-A-T analysis with AI citation readiness assessment. Use when user says "content quality", "E-E-A-T", "content analysis", "read… |
| [seo-geo](skills/seo-geo/SKILL.md) | Optimize content for AI Overviews (formerly SGE), ChatGPT web search, Perplexity, and other AI-powered search experiences. Generative Engine Optimizat… |
| [seo-geo-foundation](skills/seo-geo-foundation/SKILL.md) | Fundación SEO + GEO para CUALQUIER sitio, incluido WordPress — genera (sitios nuevos) o audita e inyecta (sitios existentes) robots.txt con allow expl… |
| [seo-hreflang](skills/seo-hreflang/SKILL.md) | Hreflang and international SEO audit, validation, and generation. Detects common mistakes, validates language/region codes, and generates correct href… |
| [seo-images](skills/seo-images/SKILL.md) | Image optimization analysis for SEO and performance. Checks alt text, file sizes, formats, responsive images, lazy loading, and CLS prevention. Use wh… |
| [seo-page](skills/seo-page/SKILL.md) | Deep single-page SEO analysis covering on-page elements, content quality, technical meta tags, schema, images, and performance. Use when user says "an… |
| [seo-plan](skills/seo-plan/SKILL.md) | Strategic SEO planning for new or existing websites. Industry-specific templates, competitive analysis, content strategy, and implementation roadmap. … |
| [seo-programmatic](skills/seo-programmatic/SKILL.md) | Programmatic SEO planning and analysis for pages generated at scale from data sources. Covers template engines, URL patterns, internal linking automat… |
| [seo-schema](skills/seo-schema/SKILL.md) | Detect, validate, and generate Schema.org structured data. JSON-LD format preferred. Use when user says "schema", "structured data", "rich results", "… |
| [seo-sitemap](skills/seo-sitemap/SKILL.md) | Analyze existing XML sitemaps or generate new ones with industry templates. Validates format, URLs, and structure. Use when user says "sitemap", "gene… |
| [seo-technical](skills/seo-technical/SKILL.md) | Technical SEO audit across 9 categories: crawlability, indexability, security, URL structure, mobile, Core Web Vitals, structured data, JavaScript ren… |

## web-studio (8)

| Skill | Qué hace |
|---|---|
| [art-direction-pro](skills/art-direction-pro/SKILL.md) | Dirección de arte por nicho para sitios premium — define vibe, tipografía editorial, paleta (tokens CSS por data-theme), motion sugerido, patrones de … |
| [awwwards-effects](skills/awwwards-effects/SKILL.md) | Biblioteca PROPIA de 285 efectos web nivel Awwwards con código fuente completo (pack Animmaster comprado con permiso de reventa) + las recetas probada… |
| [clone-reference](skills/clone-reference/SKILL.md) | Extrae PATRONES de un sitio de referencia (estructura de secciones, tipografía, paleta, modelo de interacción y motion) y los traduce al sistema del p… |
| [competitive-intel](skills/competitive-intel/SKILL.md) | Inteligencia competitiva de PREVENTA para cerrar clientes con evidencia, no opiniones. Dado un negocio (nicho + ciudad) o una lista de URLs de competi… |
| [media-pipeline](skills/media-pipeline/SKILL.md) | Genera medios cinematográficos con Higgsfield (keyframe + clips de video IA con preflight de costo SIEMPRE) y los convierte con ffmpeg a frames WebP r… |
| [motion-premium](skills/motion-premium/SKILL.md) | Vocabulario de animación premium GSAP ScrollTrigger + Lenis SIN secuencias de frames — parallax por capas, split-text reveals, galería horizontal pinn… |
| [qa-premium](skills/qa-premium/SKILL.md) | El sello de calidad de los sitios construidos con el paquete ivan-web-studio. Ejecuta qa-check.mjs (Playwright + Lighthouse) que verifica HTML crudo l… |
| [scroll-cinematic-pro](skills/scroll-cinematic-pro/SKILL.md) | Construye sitios con el efecto viral de "3D scroll" a nivel producción — un hero con video cinematográfico que se reproduce al ritmo del scroll (canva… |

## Atribución y licencias

Los skills de terceros se publican con su licencia original dentro de su carpeta (`LICENSE.txt`) y sin cambios en su contenido. Origen exacto de cada uno (repositorio, commit verificado y titular): **[TERCEROS.md](TERCEROS.md)**.

Skills de terceros (23): blender-web-pipeline, caveman, diagnose, frontend-design, grill-me, improve-codebase-architecture, lightweight-3d-effects, lottie-animations, seo, seo-audit, seo-competitor-pages, seo-content, seo-geo, seo-hreflang, seo-images, seo-page, seo-plan, seo-programmatic, seo-schema, seo-sitemap, seo-technical, threejs-webgl, zoom-out.

