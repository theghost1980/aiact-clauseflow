---
name: task-closure
description: Economía de ventana de contexto y checklist de cierre limpio antes de dar por terminada una tarea.
---

# Economía de Contexto & Cierre de Tarea

1. **Lectura Selectiva:** Antes de leer un archivo de más de 200 líneas, inspecciona solo las líneas relevantes con `offset` y `limit`. No vuelques archivos enteros innecesariamente.
2. **Verificación Pre-Cierre:**
   - Ejecuta el chequeo de tipos definido en `PROJECT.md` (ej. `pnpm typecheck`).
   - Confirma que no quedaron secretos ni `console.log` con datos sensibles.
   - En tareas de impacto o cierre de módulo, invoca el workflow `/review` antes de proponer el mensaje final de commit.
   - Marca la tarea como completada en `ROADMAP.md` (o `roadmap.md`).
3. **Aprendizajes Persistentes ("Instincts"):**
   - Si durante la tarea se superó un bug complejo, una trampa de entorno (OS/PowerShell/SSR/DB) o una decisión de arquitectura clave, propón al Human Dev añadir una regla concisa y accionable (máximo 3 líneas) en `LEARNINGS.md` en la raíz del proyecto para preservar el contexto en futuras sesiones limpias.
4. **Hitos Mayores & Promoción del Harness:**
   - Al completar un hito mayor (MVP, lanzamiento público o cierre de fase en el roadmap), recuerda al Human Dev la opción de ejecutar `/promote-harness` para consolidar los aprendizajes y sincronizar el Master Harness hacia su repositorio central (`Current-Using`).
5. **Higiene de Sesión:** Al finalizar un módulo grande, sugiere al Human Dev abrir una sesión limpia para el siguiente bloque del roadmap.
