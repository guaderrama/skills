# Matriz de QA responsive

## Viewports base

Usar los breakpoints del producto cuando existan. En su ausencia, empezar con:

| Clase | Viewport | Entrada principal | Objetivo |
|---|---:|---|---|
| Escritorio | 1440 × 900 | Mouse + teclado | Layout amplio, hover, foco y navegación fija |
| Tableta | 768 × 1024 | Touch + teclado cuando aplique | Cambio de composición, overlays y orientación |
| Móvil | 390 × 844 | Touch | Reflow, targets, safe areas, barras y teclado virtual |

Añadir 320 px de ancho para contenido especialmente denso, 1920 px para layouts de ancho libre u orientación horizontal cuando el producto lo requiera. No usar tamaños adicionales sin una hipótesis.

Registrar en cada viewport la base de selección: breakpoint del producto, dispositivo objetivo o hipótesis concreta. No imponer rangos por etiqueta; si una superficie es intencionalmente menor de 200 CSS px, declararla como viewport pequeño deliberado.

## Cruce mínimo

Declarar `comprehensive` o `focused`. Crear una fila de cobertura por combinación relevante de:

- ruta o pantalla;
- rol o permiso;
- viewport;
- estado de datos o UI;
- interacción o flujo crítico;
- preferencia de movimiento.

Dentro de cada fila, registrar resultados independientes por categoría. Cada resultado usa `passed`, `failed`, `partial` o `blocked`, referencias de evidencia y, cuando falle, identificadores de hallazgos. Una captura de la portada no cubre las demás rutas o estados.

- `passed`: exigir evidencia de la comprobación; asociar solo findings resueltos cuando el informe sea before/after.
- `failed`: exigir evidencia y al menos un finding reproducible.
- `partial`: exigir evidencia de lo ejecutado y explicar qué quedó incompleto.
- `blocked`: explicar el impedimento; no presentarlo como defecto.

En modo completo incluir escritorio, tableta y móvil. En modo focalizado limitar la matriz a la hipótesis solicitada y no extrapolar el veredicto.

Una matriz completa debe representar, al menos una vez, layout, responsive, interacción, teclado/foco, accesibilidad, movimiento, medios, rendimiento, runtime y estados; la categoría de contenido es opcional. Si una categoría no puede ejecutarse, incluirla como `blocked` con su limitación.

En modo completo incluir una comprobación de movimiento con `prefers-reduced-motion: reduce`. Una fila `not-applicable` no sustituye esa prueba; si no puede emularse, marcar el check como bloqueado.

## Checklist por capa

### Layout y responsive

- Comprobar overflow horizontal no intencional, clipping y contenido fuera del viewport.
- Comprobar reflow, orden visual/DOM, zoom y texto ampliado.
- Comprobar cabeceras, barras, modales, tooltips y contenido sticky/fixed.
- Comprobar scroll vertical, carruseles, nested scroll y retorno de posición.
- Comprobar imágenes, video, canvas, mapas y gráficos en carga, error y fallback.
- Comprobar orientación y safe areas cuando el producto se use como app instalada o móvil.

### Interacción y estados

- Recorrer el flujo principal con la entrada disponible en cada dispositivo.
- Verificar loading, empty, error, success, disabled y permisos insuficientes.
- Verificar cierre con Escape, clic exterior y control explícito cuando aplique.
- Verificar navegación atrás/adelante y preservación razonable de estado.
- Evitar acciones externas o destructivas sin autorización; usar fixtures o rutas seguras.

### Teclado, foco y semántica

- Confirmar orden lógico, foco visible, foco no oculto y ausencia de trampas.
- Confirmar nombre, rol y estado de controles; revisar anuncios dinámicos.
- Confirmar landmarks, encabezados, labels, errores asociados y alternativas de medios.
- Medir contraste con una herramienta adecuada; no estimarlo solo por apariencia.
- Tratar 44 × 44 CSS px como objetivo de usabilidad; aplicar el estándar y versión acordados para un veredicto formal.

### Movimiento y medios

- Probar con movimiento normal y con `prefers-reduced-motion: reduce`.
- Comprobar pausa/stop de movimiento automático prolongado y que el contenido siga disponible.
- Comprobar navegación rápida durante reveals y transiciones interrumpidas.
- Comprobar reproducción, mute, captions, poster, fallback y estabilidad dimensional.
- Capturar el estado inicial, el estado estable y, solo si aporta, un estado intermedio.

### Rendimiento y runtime

- Revisar consola, fallos de recursos, excepciones y solicitudes repetidas.
- Medir métricas con el método y condiciones registrados; no mezclar ejecuciones incompatibles.
- Usar presupuestos del proyecto. Sin presupuesto, reportar valores y contexto, no “aprobar” por intuición.
- Separar rendimiento de laboratorio de comportamiento observado en uso real.

## Evidencia mínima

Asignar un identificador estable a cada evidencia. Para un fallo visual: captura estable + medida o inspección de layout. Para teclado/foco: secuencia reproducible + estado de foco. Para accesibilidad semántica: DOM/árbol accesible + comportamiento. Para rendimiento: traza o métrica con condiciones. Para runtime: mensaje, URL, momento y pasos. Para movimiento: estado normal y reduced-motion.

Guardar archivos de evidencia con rutas relativas al manifiesto. Evitar rutas absolutas de la máquina; usar una URL `http`/`https` únicamente cuando la evidencia sea realmente remota.

No reutilizar una captura genérica como prueba de teclado, semántica, rendimiento o movimiento. Usar un `kind` que describa el artefacto real. Calcular SHA-256 para evidencia P0 y para comparaciones before/after.
