---
name: verify-responsive-web-quality
description: "Ejecuta QA final, acceptance testing, regresión o una auditoría responsive explícitamente completa y basada en evidencia para páginas y webapps. Usar antes de aprobar una entrega, al comparar builds o cuando se pida verificar sistemáticamente layouts, estados, interacción, teclado/foco, accesibilidad, reduced-motion, medios, animaciones, rendimiento y errores. Admitir un modo focalizado solo cuando el usuario delimite una ruta o riesgo concreto. No activar para crítica visual ordinaria, creación de movimiento, un bugfix funcional aislado ni un diagnóstico exploratorio que no solicite validación; no rediseñar ni corregir salvo petición expresa."
---

# Verify Responsive Web Quality

## Objetivo

Verificar el producto terminado en un navegador real y entregar evidencia suficiente para reproducir cada hallazgo. Mantener esta skill como control de calidad: no crear dirección visual, no inventar movimiento y no modificar el producto durante una auditoría de solo lectura.

## Límites de autoridad

- Tratar solicitudes de “auditar”, “verificar”, “revisar” o “diagnosticar” como solo lectura.
- No editar código, rediseñar pantallas, cambiar datos, enviar formularios ni completar flujos con efectos externos salvo autorización explícita.
- Si el usuario también solicita corregir, separar primero el baseline, efectuar la corrección con la herramienta o skill apropiada y repetir exactamente la misma matriz para obtener evidencia posterior.
- No declarar conformidad normativa completa a partir de una inspección parcial. Indicar estándar, alcance, herramientas y límites cuando se evalúe cumplimiento.

## Flujo obligatorio

### 1. Fijar el alcance

Registrar:

- objetivo y rutas críticas;
- URL, ruta local, build o commit verificable;
- navegador y fecha absoluta;
- usuarios, permisos y estados incluidos;
- restricciones de escritura o autenticación;
- presupuesto de rendimiento o estándar de accesibilidad, si existe.

Adoptar un alcance razonable cuando falten detalles no críticos. Preguntar solo si una elección cambia materialmente el resultado o requiere autoridad nueva.

### 2. Construir la matriz

Leer [references/qa-matrix.md](references/qa-matrix.md) antes de ejecutar la auditoría y declarar uno de estos modos:

- **Completo:** cubrir como mínimo una vista de escritorio, una de tableta y una móvil, cruzadas con las rutas, estados e interacciones relevantes; no limitarse a tres capturas de portada.
- **Focalizado:** cubrir solo la ruta, viewport, estado o riesgo solicitado y los controles necesarios para contrastarlo. Registrar las capas omitidas como fuera de alcance, no como aprobadas.

Usar los viewports predeterminados de la referencia cuando el producto no defina breakpoints. Añadir tamaños límite solo cuando exista una hipótesis concreta, como contenido denso, safe areas o navegación fija.

### 3. Preparar una línea base reproducible

- Usar un navegador real con control de viewport e inspección del DOM/runtime.
- Respetar el navegador solicitado explícitamente por el usuario.
- Registrar zoom, preferencia de movimiento, estado de autenticación y datos de prueba relevantes.
- Esperar a que fuentes, imágenes y transiciones terminen antes de capturar un estado estable.
- Repetir al menos una interacción crítica para distinguir un fallo estable de una condición transitoria.
- Mantener los datos de prueba y el orden de acciones constantes entre viewports y entre before/after.

### 4. Ejecutar por capas

En modo completo, realizar todas las capas siguientes. En modo focalizado, ejecutar las aplicables y declarar las demás fuera de alcance. Marcar cualquier comprobación intentada pero incompleta como parcial o bloqueada, nunca como aprobada.

1. **Layout y responsive:** comprobar clipping, overflow accidental, reflow, densidad, legibilidad, overlays, barras fijas, scroll traps, safe areas, orientación y zoom.
2. **Interacción y estados:** recorrer acciones principales con puntero y touch cuando aplique; inspeccionar loading, empty, error, success, disabled, hover, focus, modal, menú y navegación atrás.
3. **Teclado y foco:** verificar orden de tabulación, foco visible y no oculto, escape, activación, retorno de foco y ausencia de trampas.
4. **Accesibilidad:** revisar landmarks, jerarquía de encabezados, nombres accesibles, etiquetas, alternativas de medios, contraste medido, targets, anuncios dinámicos y reflow. Combinar inspección visual y semántica.
5. **Movimiento y medios:** probar `prefers-reduced-motion`, pausa de movimiento automático, controles de video/audio, poster/fallback, estabilidad de layout y comportamiento al navegar rápidamente.
6. **Rendimiento y runtime:** revisar errores de consola, recursos fallidos, tareas largas, cambios de layout y métricas disponibles. Aplicar presupuestos del proyecto; si no existen, reportar mediciones sin inventar umbrales.
7. **Consistencia entre estados:** repetir el flujo crítico en cada clase de viewport y comparar resultados, no solo apariencia.

No usar una captura como única evidencia para foco, semántica, contraste, rendimiento o movimiento reducido.

### 5. Clasificar la evidencia

Etiquetar cada hallazgo material:

- **Observado:** reproducido o medido directamente. Incluir ruta, viewport, estado, pasos, resultado esperado, resultado real y evidencia.
- **Inferido:** riesgo razonado que no se reprodujo. Explicar la base y la comprobación faltante. No presentarlo como defecto confirmado.

Registrar **bloqueado** como resultado de una comprobación de cobertura y como limitación, no como tipo de hallazgo. Explicar qué se intentó y qué acceso, datos, entorno o herramienta faltan.

No asignar P0 a una inferencia. Reducir confianza cuando la evidencia dependa de una sola ejecución o de una emulación incompleta.

### 6. Priorizar

- **P0:** impide una tarea crítica de forma amplia, causa pérdida/corrupción de datos o crea un riesgo inmediato grave. Requerir reproducción directa y evidencia fuerte.
- **P1:** rompe o dificulta seriamente un flujo principal, una clase de viewport o el acceso por teclado/asistencia, aunque exista alternativa.
- **P2:** degradación no bloqueante de claridad, consistencia, rendimiento, control o pulido.

Priorizar por impacto y alcance, no por espectacularidad visual. Separar defectos de recomendaciones opcionales.

### 7. Entregar el informe

Comenzar con el resultado ejecutivo. Incluir, en este orden:

1. veredicto y riesgos principales;
2. cobertura ejecutada y huecos;
3. hallazgos P0, P1 y P2;
4. detalle reproducible de cada hallazgo;
5. comprobaciones importantes que pasaron;
6. limitaciones y siguiente verificación recomendada.

Para cada hallazgo incluir identificador estable, tipo de afirmación, confianza, ruta, viewport, estado, pasos, esperado, observado, evidencia y siguiente acción. No convertir el informe en un rediseño ni implementar correcciones sin permiso.

## Manifiesto reproducible

Leer [references/audit-report-schema.md](references/audit-report-schema.md) cuando se deba guardar, transferir o comparar la auditoría. Usar [references/audit-report.example.json](references/audit-report.example.json) como forma, no como contenido.

Resolver las referencias y scripts incluidos con la skill desde el directorio que contiene este `SKILL.md`. Resolver los archivos de evidencia del informe desde el directorio que contiene el manifiesto, para que el bundle de auditoría sea transferible.

Cuando se escriba un manifiesto JSON, validarlo antes de entregar:

```bash
python3 <skill-directory>/scripts/validate_audit_report.py path/to/audit-report.json
```

Corregir todos los errores del validador. Si la entrega es solo por chat, conservar los mismos campos conceptuales aunque no se cree un archivo.

## Before/after

Generar comparación before/after únicamente cuando el usuario haya autorizado cambios o haya proporcionado dos builds. Reutilizar rutas, estados, viewports, datos y pasos. No llamar “resuelto” a un hallazgo sin evidencia posterior equivalente; marcarlo como “no verificado” si no se puede repetir.

## Criterio de salida

Finalizar solo cuando:

- la matriz ejecutada o sus huecos estén explícitos;
- todo P0/P1 observado tenga pasos y evidencia;
- en modo completo, teclado/foco, movimiento reducido, errores de runtime y los tres tipos de viewport se hayan comprobado o marcado como parciales/bloqueados;
- en modo focalizado, la hipótesis solicitada se haya comprobado o quede explícitamente bloqueada sin extender el veredicto al resto del producto;
- las inferencias estén separadas de los defectos confirmados;
- el informe no afirme herramientas, dispositivos o pruebas que no se utilizaron.
