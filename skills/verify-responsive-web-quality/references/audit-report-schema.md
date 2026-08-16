# Esquema del manifiesto de auditoría

Usar JSON UTF-8 con `schema_version: "1.1"`. El validador confirma estructura y coherencia; no certifica por sí solo que una prueba ocurrió ni que el producto cumple una norma.

## Campos raíz

- `mode`: `comprehensive` o `focused`.
- `verdict`: `pass`, `pass-with-risks`, `fail` o `blocked`.
- `target`: objeto con `name`, `url` o `path`, `tested_at` con zona horaria, `scope` y `version` opcional.
- `environment`: objeto con `browser`, `platform`, `zoom_percent`, `auth_state`, `test_data` y `performance` opcional. `browser` contiene `name` y `version`. Si se ejecutan checks de rendimiento, `performance` registra `method`, `network_profile`, `cpu_profile` y `runs`.
- `viewports`: lista de objetos con `id`, `class`, `width`, `height` y `basis`, que explica el breakpoint del producto o la hipótesis probada. En modo completo incluir `desktop`, `tablet` y `mobile`; en modo focalizado, al menos uno. Para una superficie intencionalmente menor de 200 CSS px, añadir `intentional_small_viewport: true`.
- `evidence`: catálogo de objetos con `id`, `kind`, `ref`, `note` opcional y `sha256` opcional. Usar rutas relativas al manifiesto o URLs `http`/`https`; las rutas locales absolutas no son portables. El validador comprueba el digest de archivos locales cuando se proporciona.
- `coverage`: filas que describen `id`, `route`, `role`, `viewport_id`, `state`, `interaction`, `motion_preference` y resultados en `checks`.
- `findings`: defectos observados o riesgos inferidos priorizados.
- `summary`: conteos enteros exactos para `P0`, `P1`, `P2`, `observed` e `inferred`.
- `limitations`: lista de huecos o condiciones que limitan las conclusiones. Es obligatoria cuando existe un check `partial` o `blocked`.

## Checks de cobertura

Cada objeto de `checks` contiene:

- `category`: `layout`, `responsive`, `interaction`, `keyboard-focus`, `accessibility`, `motion`, `media`, `performance`, `runtime`, `state` o `content`.
- `outcome`: `passed`, `failed`, `partial` o `blocked`.
- `evidence_ids`: evidencias del catálogo. Requeridas para `passed`, `failed` y `partial`; al menos un `kind` debe ser compatible con la categoría (por ejemplo, foco/teclado, accesibilidad, motion, rendimiento o runtime, no una captura genérica para todo).
- `finding_ids`: findings relacionados. Requeridos para `failed`; deben estar vacíos para `blocked`. Un check `passed` solo puede enlazar findings `resolved` en una comparación before/after.
- `limitation`: texto requerido para `partial` o `blocked`.

Un check fallido debe enlazar un finding abierto, observado y reproducido de la misma ruta, viewport, estado y categoría. El check y el finding deben compartir al menos una evidencia. Todo finding debe estar enlazado desde al menos un check.

En modo `comprehensive`, la cobertura debe incluir como mínimo las categorías `layout`, `responsive`, `interaction`, `keyboard-focus`, `accessibility`, `motion`, `media`, `performance`, `runtime` y `state`, aunque una comprobación termine bloqueada. `content` es opcional. También debe existir un check de motion con `motion_preference: "reduce"`, aunque quede bloqueado.

## Campos de un finding

- `id`: identificador estable como `LAYOUT-001`.
- `title`: síntesis específica.
- `category`: una categoría de check.
- `severity`: `P0`, `P1` o `P2`.
- `claim_type`: `observed` o `inferred`.
- `confidence`: `high`, `medium` o `low`.
- `status`: `open`, `resolved` o `not-reproduced`.
- `reproduced`: booleano que debe concordar con el estado y el tipo de afirmación.
- `route`, `state` y `viewports`.
- `steps`: secuencia de reproducción o comprobación.
- `expected` y `actual`.
- `evidence_ids`: referencias al catálogo.
- `next_action`: siguiente comprobación o dirección de corrección, sin implementar cambios.
- `basis`: obligatorio para afirmaciones inferidas.
- `before_after`: obligatorio cuando `status` sea `resolved`, con listas no vacías y distintas `before_evidence_ids` y `after_evidence_ids`.

Los findings observados abiertos deben estar reproducidos; los resueltos o no reproducidos deben usar `reproduced: false`. Las inferencias requieren `basis`, permanecen `open`, usan `reproduced: false`, no pueden ser P0 y no se presentan como defectos confirmados. Un P0 debe ser observado y de confianza alta; si está abierto debe reproducirse y, si está resuelto, debe dejar de reproducirse. La evidencia P0 exige al menos dos tipos, artefactos y SHA-256 distintos. Un finding resuelto debe ser observado y enlazar artefactos before/after con referencias y SHA-256 distintos.

## Coherencia del veredicto

- `fail`: existe un check fallido o un P0/P1 observado y abierto.
- `blocked`: todos los checks están bloqueados.
- `pass-with-risks`: no hay fallos, pero existe un check parcial/bloqueado o un finding abierto.
- `pass`: no hay fallos, parciales, bloqueos ni findings abiertos.

Validar el manifiesto con `scripts/validate_audit_report.py` antes de entregarlo. `STRUCTURALLY VALID` significa que la forma y las relaciones internas son coherentes, no que la auditoría sea verdadera ni suficiente.
