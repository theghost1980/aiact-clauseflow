---
description: Promueve los aprendizajes universales y sincroniza el Master AI Harness hacia el repositorio central upstream
---

Sigue este procedimiento para consolidar el conocimiento y actualizar el Harness central:

1. **Lectura de Configuración:**
   - Lee `PROJECT.md` y obtén la ruta definida en `Harness Upstream Path`.
   - Si no está definida, solicita al Human Dev la ruta absoluta de destino.

2. **Curaduría de `LEARNINGS.md`:**
   - Si existe `LEARNINGS.md` en la raíz del proyecto, examina las entradas registradas.
   - Separa las reglas específicas de este proyecto de las **reglas técnicas universales** (errores de TypeScript, peculiaridades de Node.js, trampas de PowerShell, SSR, Next.js, etc.).
   - Prepara una versión consolidada para el upstream.

3. **Auditoría y Plan de Copia:**
   - Identifica los componentes agnósticos del Master AI Harness a sincronizar:
     - Directorio `.agent/` (reglas y workflows).
     - Directorio `.claude/` (settings.json, hooks, skills).
     - `CLAUDE.md`.
     - `README-HARNESS.md`.
     - `LEARNINGS.md` (acumulado universal).
   - Muestra al Human Dev la lista exacta de cambios o copias que se realizarán en el destino.

4. **Ejecución y Verificación:**
   - Previa aprobación del Human Dev, copia los archivos al directorio upstream.
   - Ejecuta `node .claude/hooks/test-hooks.mjs` en el destino o valida que la estructura sea íntegra.

5. **Registro de Trazabilidad (`HARNESS-SYNC-LOG.md`):**
   - Agrega una nueva entrada al archivo `HARNESS-SYNC-LOG.md` ubicado en el directorio upstream con el siguiente formato:
     ```markdown
     ## [AAAA-MM-DD HH:MM] — <Título breve de la sincronización>
     - **Proyecto de Origen:** `<Nombre del Proyecto extraído de PROJECT.md>`
     - **Novedades / Mejoras:** <Lista concisa de archivos nuevos, modificados o reglas añadidas>
     - **Aprendizajes Transferidos:** <Resumen de trampas o patrones genéricos agregados a LEARNINGS.md>
     - **Estado de Validación:** <Resultado de test-hooks u otras verificaciones>
     ```
